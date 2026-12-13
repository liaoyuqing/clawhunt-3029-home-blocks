"""首页 5 种区块 schema 的矩阵、边界与入口测试。

AC1：每种区块各有通过与失败用例；AC2：主标题 25 字失败且错误含 title；AC3：value 与 stat_ref 全空失败。
"""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from app.site.home.blocks import (
    HOME_BLOCK_ORDER,
    HomeBlockError,
    HomeBlockPayload,
    errors_as_dicts,
    validate_home_block,
)
from app.site.home.seed_data import HOME_BLOCKS

MEDIA_ID = "cf7a8b9c-0dbe-4f60-8132-556677889900"
EVENT_A = "9c4d5e6f-7a8b-4c3d-9e0f-223344556677"
EVENT_B = "ad5e6f7a-8b9c-4d4e-8f10-334455667788"
EVENT_C = "be6f7a8b-9cad-4e5f-9021-445566778899"
EVENT_D = "cf8b9cad-0dbe-4f60-8132-556677889900"

TITLE_OK = "示例科技会员空间产业资源连接服务平台欢迎您的到来"
TITLE_24 = "示例科技会员空间产业资源连接服务平台欢迎您的到来"
TITLE_25 = "示例科技会员空间产业资源连接服务平台欢迎您的到来和"


def hero_payload(**overrides):
    data = {
        "title": "示例科技会员空间产业资源连接服务平台",
        "subtitle": "面向成长型企业的会员制商务空间，提供场地与资源对接服务。",
        "bg_media_id": MEDIA_ID,
        "primary_button": {"text": "预约参观", "url": "https://example.com/visit"},
        "secondary_button": {"text": "了解权益", "url": "https://example.com/membership"},
    }
    data.update(overrides)
    return data


def stat_item(**overrides):
    data = {
        "label": "会员企业",
        "value": 128,
        "unit": "家",
        "source_note": "示例数据：会员台账",
    }
    data.update(overrides)
    return data


def stats_payload(*items):
    return {"items": list(items)}


def events_payload(**overrides):
    data = {"mode": "manual", "event_ids": [EVENT_A, EVENT_B]}
    data.update(overrides)
    return data


def teaser_payload(*slugs):
    return {"slugs": list(slugs)}


def cta_payload(**overrides):
    data = {
        "title": "申请加入会员空间",
        "description": "提交企业资料后由会员服务团队联系，完成资格确认后即可使用空间与资源对接服务。",
        "button_text": "立即申请",
    }
    data.update(overrides)
    return data


def errors(exc: ValidationError, block_type: str | None = None):
    return errors_as_dicts(exc, block_type)


# ---------------------------------------------------------------------------
# AC1：5 种区块各一条通过、一条失败（矩阵 10 条）
# ---------------------------------------------------------------------------


def test_hero_ok():
    model = validate_home_block("hero", hero_payload())
    assert model.block_type == "hero"
    assert model.title == "示例科技会员空间产业资源连接服务平台"
    assert model.primary_button.url == "https://example.com/visit"
    assert model.secondary_button is not None


def test_hero_title_too_long():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(title="标" * 25))
    first = errors(exc.value, "hero")[0]
    assert first["loc"] == "title"
    assert first["code"] == "string_too_long"
    assert "title" in str(exc.value)


def test_highlight_stats_ok():
    model = validate_home_block(
        "highlight_stats",
        stats_payload(stat_item(), stat_item(label="覆盖方向", value=8), stat_item(label="年均活动", value=60)),
    )
    assert model.block_type == "highlight_stats"
    assert len(model.items) == 3


def test_highlight_stats_value_and_ref_both_empty():
    items = [
        stat_item(),
        stat_item(label="覆盖方向", value=8),
        stat_item(label="产业占比", value=None, stat_ref=None),
    ]
    with pytest.raises(ValidationError) as exc:
        validate_home_block("highlight_stats", stats_payload(*items))
    found = errors(exc.value, "highlight_stats")
    assert any(err["loc"] == "items.2" for err in found), found
    target = next(err for err in found if err["loc"] == "items.2")
    assert target["code"] == "value_error"
    assert "value 与 stat_ref" in target["message"]


def test_featured_events_ok():
    model = validate_home_block("featured_events", events_payload())
    assert model.mode == "manual"
    assert len(model.event_ids) == 2


def test_featured_events_auto_with_ids():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("featured_events", events_payload(mode="auto", event_ids=[EVENT_A]))
    found = errors(exc.value, "featured_events")
    assert any(err["code"] == "value_error" and "auto" in err["message"] for err in found)


def test_space_teaser_ok():
    model = validate_home_block("space_teaser", teaser_payload("member-lounge", "industry-salon"))
    assert model.slugs == ["member-lounge", "industry-salon"]


def test_space_teaser_one_slug():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("space_teaser", teaser_payload("member-lounge"))
    first = errors(exc.value, "space_teaser")[0]
    assert first["loc"] == "slugs"
    assert first["code"] == "too_short"


def test_join_cta_ok():
    model = validate_home_block("join_cta", cta_payload())
    assert model.title == "申请加入会员空间"
    assert model.button_text == "立即申请"


def test_join_cta_button_too_long():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("join_cta", cta_payload(button_text="立即申请加入会员空间核心权益"))
    first = errors(exc.value, "join_cta")[0]
    assert first["loc"] == "button_text"
    assert first["code"] == "string_too_long"


# ---------------------------------------------------------------------------
# AC2：主标题 24/25 边界，错误信息包含字段名 title
# ---------------------------------------------------------------------------


def test_hero_title_24_chars_ok():
    assert len(TITLE_24) == 24
    model = validate_home_block("hero", hero_payload(title=TITLE_24))
    assert model.title == TITLE_24


def test_hero_title_25_chars_fails_with_field_name():
    assert len(TITLE_25) == 25
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(title=TITLE_25))
    found = errors(exc.value, "hero")
    target = next(err for err in found if err["loc"] == "title")
    assert target["code"] == "string_too_long"
    assert "24" in target["message"]
    assert "title" in str(exc.value)


def test_hero_subtitle_60_chars_ok():
    subtitle = "副标题" * 20
    assert len(subtitle) == 60
    model = validate_home_block("hero", hero_payload(subtitle=subtitle))
    assert model.subtitle == subtitle


def test_hero_subtitle_61_chars_fails():
    subtitle = "副标题" * 20 + "。"
    assert len(subtitle) == 61
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(subtitle=subtitle))
    target = next(err for err in errors(exc.value, "hero") if err["loc"] == "subtitle")
    assert target["code"] == "string_too_long"


# ---------------------------------------------------------------------------
# AC3：value / stat_ref 三格覆盖 + 项数边界 3/2/6/7
# ---------------------------------------------------------------------------


def test_stats_only_value_ok():
    model = validate_home_block("highlight_stats", stats_payload(stat_item(), stat_item(label="方向", value=8), stat_item(label="活动", value=60)))
    assert model.items[0].stat_ref is None
    assert model.items[0].value == 128


def test_stats_only_stat_ref_ok():
    ref_item = stat_item(label="产业占比", value=None, unit="‱", stat_ref="industry_share_bp")
    model = validate_home_block(
        "highlight_stats", stats_payload(stat_item(), stat_item(label="方向", value=8), ref_item)
    )
    assert model.items[2].value is None
    assert model.items[2].stat_ref == "industry_share_bp"


def test_stats_both_empty_fails_at_item_index_2():
    items = [
        stat_item(),
        stat_item(label="方向", value=8),
        stat_item(label="占比", value=None, stat_ref=None),
    ]
    with pytest.raises(ValidationError) as exc:
        validate_home_block("highlight_stats", stats_payload(*items))
    found = errors(exc.value, "highlight_stats")
    target = next(err for err in found if err["loc"] == "items.2")
    assert target["code"] == "value_error"
    assert "value 与 stat_ref" in target["message"]


def test_stats_three_items_ok():
    model = validate_home_block(
        "highlight_stats", stats_payload(stat_item(), stat_item(label="方向", value=8), stat_item(label="活动", value=60))
    )
    assert len(model.items) == 3


def test_stats_two_items_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("highlight_stats", stats_payload(stat_item(), stat_item(label="方向", value=8)))
    assert errors(exc.value)[0]["code"] == "too_short"


def test_stats_six_items_ok():
    model = validate_home_block("highlight_stats", stats_payload(*[stat_item(label=f"指标{i}") for i in range(6)]))
    assert len(model.items) == 6


def test_stats_seven_items_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("highlight_stats", stats_payload(*[stat_item(label=f"指标{i}") for i in range(7)]))
    assert errors(exc.value)[0]["code"] == "too_long"


def test_stats_negative_value_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("highlight_stats", stats_payload(stat_item(value=-1)))
    found = errors(exc.value)
    assert any(err["loc"] == "items.0.value" and err["code"] == "greater_than_equal" for err in found)


# ---------------------------------------------------------------------------
# featured_events：manual 0–3、auto 不带 ID、重复与非法值
# ---------------------------------------------------------------------------


def test_featured_events_manual_zero_ok():
    model = validate_home_block("featured_events", events_payload(mode="manual", event_ids=[]))
    assert model.event_ids == []


def test_featured_events_manual_three_ok():
    model = validate_home_block("featured_events", events_payload(mode="manual", event_ids=[EVENT_A, EVENT_B, EVENT_C]))
    assert len(model.event_ids) == 3


def test_featured_events_manual_four_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block(
            "featured_events", events_payload(mode="manual", event_ids=[EVENT_A, EVENT_B, EVENT_C, EVENT_D])
        )
    assert any("3 个活动" in err["message"] for err in errors(exc.value))


def test_featured_events_auto_empty_ok():
    model = validate_home_block("featured_events", events_payload(mode="auto", event_ids=[]))
    assert model.mode == "auto"
    assert model.event_ids == []


def test_featured_events_auto_with_ids_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("featured_events", events_payload(mode="auto", event_ids=[EVENT_A]))
    assert any("不得携带 event_ids" in err["message"] for err in errors(exc.value))


def test_featured_events_duplicate_ids_fail():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("featured_events", events_payload(event_ids=[EVENT_A, EVENT_A]))
    assert any("不得重复" in err["message"] for err in errors(exc.value))


def test_featured_events_bad_mode_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("featured_events", events_payload(mode="recent"))
    assert any(err["code"] == "literal_error" for err in errors(exc.value))


def test_featured_events_bad_uuid_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("featured_events", events_payload(event_ids=["not-a-uuid"]))
    assert any(err["loc"] == "event_ids" for err in errors(exc.value))


# ---------------------------------------------------------------------------
# space_teaser：2–4 个、slug 格式、重复
# ---------------------------------------------------------------------------


def test_space_teaser_two_ok():
    assert len(validate_home_block("space_teaser", teaser_payload("a", "b-2")).slugs) == 2


def test_space_teaser_four_ok():
    model = validate_home_block("space_teaser", teaser_payload("a", "b", "c", "d"))
    assert len(model.slugs) == 4


def test_space_teaser_five_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("space_teaser", teaser_payload("a", "b", "c", "d", "e"))
    assert errors(exc.value)[0]["code"] == "too_long"


def test_space_teaser_bad_slug_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("space_teaser", teaser_payload("member-lounge", "Industry Salon"))
    assert any(err["code"] == "string_pattern_mismatch" for err in errors(exc.value))


def test_space_teaser_duplicate_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("space_teaser", teaser_payload("member-lounge", "member-lounge"))
    assert any("不得重复" in err["message"] for err in errors(exc.value))


# ---------------------------------------------------------------------------
# join_cta 与 hero 其他边界
# ---------------------------------------------------------------------------


def test_join_cta_title_30_ok():
    model = validate_home_block("join_cta", cta_payload(title="标" * 30))
    assert len(model.title) == 30


def test_join_cta_title_31_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("join_cta", cta_payload(title="标" * 31))
    assert errors(exc.value)[0]["loc"] == "title"


def test_join_cta_description_120_ok():
    model = validate_home_block("join_cta", cta_payload(description="说" * 120))
    assert len(model.description) == 120


def test_join_cta_description_121_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("join_cta", cta_payload(description="说" * 121))
    assert errors(exc.value)[0]["loc"] == "description"


def test_hero_blank_title_fails():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(title="   "))
    found = errors(exc.value)
    assert any(err["loc"] == "title" and err["code"] == "string_too_short" for err in found)


def test_hero_missing_primary_button_fails():
    payload = hero_payload()
    payload.pop("primary_button")
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", payload)
    target = next(err for err in errors(exc.value) if err["loc"] == "primary_button")
    assert target["code"] == "missing"


def test_hero_button_url_must_be_http():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(primary_button={"text": "预约参观", "url": "example.com/visit"}))
    assert any(err["loc"] == "primary_button.url" and err["code"] == "value_error" for err in errors(exc.value))


def test_hero_bg_media_id_must_be_uuid():
    with pytest.raises(ValidationError) as exc:
        validate_home_block("hero", hero_payload(bg_media_id="media-001"))
    assert any(err["loc"] == "bg_media_id" for err in errors(exc.value))


def test_hero_extra_field_forbidden():
    with pytest.raises(HomeBlockError) as exc:
        validate_home_block("hero", hero_payload(background_color="#fff"))
    assert "background_color" in str(exc.value)


# ---------------------------------------------------------------------------
# 入口与判别联合
# ---------------------------------------------------------------------------


def test_validate_home_block_unknown_type():
    with pytest.raises(HomeBlockError) as exc:
        validate_home_block("carousel", {"title": "x"})
    assert "hero" in str(exc.value) and "join_cta" in str(exc.value)


def test_validate_home_block_type_mismatch():
    payload = cta_payload()
    payload["block_type"] = "join_cta"
    with pytest.raises(HomeBlockError) as exc:
        validate_home_block("hero", payload)
    assert "不一致" in str(exc.value)


def test_discriminator_invalid_tag():
    adapter = TypeAdapter(HomeBlockPayload)
    with pytest.raises(ValidationError) as exc:
        adapter.validate_python({"block_type": "carousel", "title": "x"})
    assert any(err["code"] == "union_tag_invalid" for err in errors(exc.value))


def test_home_block_order_constant():
    assert HOME_BLOCK_ORDER == {
        "hero": 10,
        "highlight_stats": 20,
        "featured_events": 30,
        "space_teaser": 40,
        "join_cta": 50,
    }


def test_seed_payloads_all_validate():
    assert len(HOME_BLOCKS) == 5
    types = []
    for block_type, payload in HOME_BLOCKS:
        model = validate_home_block(block_type, payload)
        types.append(model.block_type)
    assert types == ["hero", "highlight_stats", "featured_events", "space_teaser", "join_cta"]
