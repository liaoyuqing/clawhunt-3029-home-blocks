"""首页 5 种内容区块的 Pydantic v2 schema 与默认排序。

设计约束（见 README / docs/home-blocks.md）：
- 长度与必填规则只在本模块实现一次，种子脚本与 API 共用 validate_home_block()；
- 5 个模型的 block_type 用 Literal 固定，判别联合据此分发；
- 错误统一输出 {block_type, loc, code, message}，loc 为点号路径（如 items.2.stat_ref）。
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Mapping, Union
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

# 默认排序：10/20/30/40/50，留出间隔便于日后插位。种子脚本与测试引用同一常量。
HOME_BLOCK_ORDER: dict[str, int] = {
    "hero": 10,
    "highlight_stats": 20,
    "featured_events": 30,
    "space_teaser": 40,
    "join_cta": 50,
}

# 空间 slug：小写字母或数字开头，之后允许小写字母、数字、连字符，最长 64。
SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{0,63}$"
# 统计接口字段名：小写字母开头，之后小写字母、数字、下划线，最长 64。
STAT_REF_PATTERN = r"^[a-z][a-z0-9_]{0,63}$"

_MAX_URL_LENGTH = 500


# extra="allow"：不让一个未知字段掩盖同一次提交里的长度/必填错误；
# 未知字段由 validate_home_block() 统一拒绝（reject_unknown_keys）。
_MODEL_CONFIG = ConfigDict(extra="allow")


class HomeBlockError(ValueError):
    """首页区块入口层的业务错误（未知类型、类型不匹配）。"""


class BlockButton(BaseModel):
    """按钮：文案 1–8 字，链接必须是 http(s) 绝对地址。"""

    model_config = _MODEL_CONFIG

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8)]
    url: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=_MAX_URL_LENGTH)]

    @field_validator("url")
    @classmethod
    def _require_http_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("url 必须是 http(s) 绝对地址")
        return value


class HeroBlock(BaseModel):
    """首屏横幅：主标题 ≤24 字，副标题 ≤60 字，背景图 media_id，主按钮必填、次按钮可选。"""

    model_config = _MODEL_CONFIG

    block_type: Literal["hero"] = "hero"
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=24)]
    subtitle: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] | None = None
    bg_media_id: str
    primary_button: BlockButton
    secondary_button: BlockButton | None = None

    @field_validator("bg_media_id")
    @classmethod
    def _require_media_id(cls, value: str) -> str:
        from uuid import UUID

        try:
            UUID(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("bg_media_id 必须是媒体库的 UUID") from exc
        return str(UUID(value))


class HighlightStatItem(BaseModel):
    """亮点数字的一项：label/value/unit/source_note，value 与 stat_ref 至少填一个。"""

    model_config = _MODEL_CONFIG

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    value: int | None = Field(default=None, ge=0)
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8)]
    source_note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    stat_ref: Annotated[str, StringConstraints(strip_whitespace=True, pattern=STAT_REF_PATTERN)] | None = None

    @model_validator(mode="after")
    def _require_value_or_stat_ref(self) -> "HighlightStatItem":
        if self.value is None and not self.stat_ref:
            raise ValueError("value 与 stat_ref 至少填一个：value 为人工公开数字，stat_ref 为统计接口字段名")
        return self


class HighlightStatsBlock(BaseModel):
    """亮点数字：3–6 项。"""

    model_config = _MODEL_CONFIG

    block_type: Literal["highlight_stats"] = "highlight_stats"
    items: list[HighlightStatItem] = Field(min_length=3, max_length=6)


class FeaturedEventsBlock(BaseModel):
    """推荐活动：manual 手选 0–3 个活动 ID；auto 自动取最近 3 场公开活动，不得携带 event_ids。"""

    model_config = _MODEL_CONFIG

    block_type: Literal["featured_events"] = "featured_events"
    mode: Literal["manual", "auto"]
    event_ids: list[str] = Field(default_factory=list)

    @field_validator("event_ids")
    @classmethod
    def _require_uuid_event_ids(cls, values: list[str]) -> list[str]:
        from uuid import UUID

        normalized: list[str] = []
        for value in values:
            try:
                normalized.append(str(UUID(value)))
            except (TypeError, ValueError) as exc:
                raise ValueError("event_ids 的每一项都必须是活动 UUID") from exc
        return normalized

    @model_validator(mode="after")
    def _check_mode(self) -> "FeaturedEventsBlock":
        if len(set(self.event_ids)) != len(self.event_ids):
            raise ValueError("event_ids 不得重复")
        if self.mode == "manual" and len(self.event_ids) > 3:
            raise ValueError("manual 模式最多手选 3 个活动")
        if self.mode == "auto" and self.event_ids:
            raise ValueError("auto 模式不得携带 event_ids，请先清空手选再切换")
        return self


class SpaceTeaserBlock(BaseModel):
    """空间推荐位：2–4 个空间 slug，不重复。"""

    model_config = _MODEL_CONFIG

    block_type: Literal["space_teaser"] = "space_teaser"
    slugs: list[Annotated[str, StringConstraints(strip_whitespace=True, pattern=SLUG_PATTERN)]] = Field(
        min_length=2, max_length=4
    )

    @model_validator(mode="after")
    def _unique_slugs(self) -> "SpaceTeaserBlock":
        if len(set(self.slugs)) != len(self.slugs):
            raise ValueError("slugs 不得重复")
        return self


class JoinCtaBlock(BaseModel):
    """入会引导：标题 ≤30 字、说明 ≤120 字、按钮文案 ≤12 字。"""

    model_config = _MODEL_CONFIG

    block_type: Literal["join_cta"] = "join_cta"
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    button_text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12)]


HomeBlockPayload = Annotated[
    Union[HeroBlock, HighlightStatsBlock, FeaturedEventsBlock, SpaceTeaserBlock, JoinCtaBlock],
    Field(discriminator="block_type"),
]

_PAYLOAD_ADAPTER: TypeAdapter[HomeBlockPayload] = TypeAdapter(HomeBlockPayload)

BLOCK_MODELS: dict[str, type[BaseModel]] = {
    "hero": HeroBlock,
    "highlight_stats": HighlightStatsBlock,
    "featured_events": FeaturedEventsBlock,
    "space_teaser": SpaceTeaserBlock,
    "join_cta": JoinCtaBlock,
}


def validate_home_block(block_type: str, payload: Mapping[str, Any]) -> HomeBlockPayload:
    """入口：按 block_type 校验 payload 并返回对应模型实例。

    未知 block_type 抛 HomeBlockError；payload 内的 block_type 与入参不一致也抛
    HomeBlockError，避免「用 hero 的 schema 校验了 join_cta 的内容」。
    """
    if block_type not in HOME_BLOCK_ORDER:
        legal = ", ".join(HOME_BLOCK_ORDER)
        raise HomeBlockError(f"未知 block_type: {block_type!r}，合法取值：{legal}")

    data = dict(payload)
    declared = data.get("block_type", block_type)
    if declared != block_type:
        raise HomeBlockError(f"payload.block_type={declared!r} 与入参 block_type={block_type!r} 不一致")
    data["block_type"] = block_type
    model = _PAYLOAD_ADAPTER.validate_python(data)
    reject_unknown_keys(block_type, model)
    return model


def errors_as_dicts(exc: ValidationError, block_type: str | None = None) -> list[dict[str, Any]]:
    """把 ValidationError 转成前端可直接消费的四段结构 {block_type, loc, code, message}。

    loc 去掉判别联合自动加上的 block_type 前缀（hero.title → title），
    未知字段（extra）逐条报成 value_error，loc 为字段名本身。
    """
    result: list[dict[str, Any]] = []
    for error in exc.errors():
        parts = list(error.get("loc", ()))
        if parts and parts[0] in HOME_BLOCK_ORDER:
            parts = parts[1:]
        result.append(
            {
                "block_type": block_type,
                "loc": ".".join(str(part) for part in parts),
                "code": error.get("type"),
                "message": error.get("msg"),
            }
        )
    return result


def unknown_extra_keys(model: BaseModel) -> dict[str, Any]:
    """返回模型上 extra="allow" 收下的未知字段。"""
    extra = getattr(model, "__pydantic_extra__", None) or {}
    return dict(extra)


def reject_unknown_keys(block_type: str, payload: "HomeBlockPayload") -> None:
    """把未知字段汇总成一条 value_error 抛出，阻止带脏字段的区块落库。"""
    extras = unknown_extra_keys(payload)
    if not extras:
        return
    names = ", ".join(sorted(extras))
    raise HomeBlockError(f"{block_type} 组不接受未知字段：{names}")
