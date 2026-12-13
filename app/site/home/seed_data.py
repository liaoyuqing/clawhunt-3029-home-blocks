"""首页虚构种子数据（企业名使用「示例科技有限公司」一类名称，不含真实信息）。"""

from __future__ import annotations

from typing import Any
from uuid import UUID

# 演示租户与站点：全部为固定 UUID，便于重复执行与查询核对。
ORG_ID = UUID("6f1c2d3e-4a5b-4c6d-8e7f-900112233445")
SITE_ID = UUID("7a2b3c4d-5e6f-4a1b-9c8d-001122334455")
CREATED_BY = UUID("8b3c4d5e-6f7a-4b2c-8d9e-112233445566")

PAGE_SLUG = "home"
PAGE_TYPE = "home"
PAGE_TITLE = "首页"

# 活动与空间均为虚构标识。
EVENT_IDS = [
    "9c4d5e6f-7a8b-4c3d-9e0f-223344556677",
    "ad5e6f7a-8b9c-4d4e-8f10-334455667788",
    "be6f7a8b-9cad-4e5f-9021-445566778899",
]
SPACE_SLUGS = ["member-lounge", "industry-salon", "growth-lab"]
BG_MEDIA_ID = "cf7a8b9c-0dbe-4f60-8132-556677889900"

# (block_type, payload)；排序统一取 HOME_BLOCK_ORDER。
HOME_BLOCKS: list[tuple[str, dict[str, Any]]] = [
    (
        "hero",
        {
            "title": "示例科技会员空间产业资源连接服务平台",
            "subtitle": "面向成长型企业的会员制商务空间，提供场地、资源对接与产业活动的一站式服务。",
            "bg_media_id": BG_MEDIA_ID,
            "primary_button": {"text": "预约参观", "url": "https://example.com/visit"},
            "secondary_button": {"text": "了解会员权益", "url": "https://example.com/membership"},
        },
    ),
    (
        "highlight_stats",
        {
            "items": [
                {
                    "label": "会员企业",
                    "value": 128,
                    "unit": "家",
                    "source_note": "示例数据：截至上月会员台账",
                },
                {
                    "label": "覆盖产业方向",
                    "value": 8,
                    "unit": "个",
                    "source_note": "示例数据：产业方向目录",
                },
                {
                    "label": "年均活动",
                    "value": 60,
                    "unit": "场",
                    "source_note": "示例数据：近三年活动场次均值",
                },
                {
                    "label": "产业方向占比",
                    "unit": "‱",
                    "source_note": "引用统计接口字段，由前端按接口返回值渲染",
                    "stat_ref": "industry_share_bp",
                },
            ]
        },
    ),
    (
        "featured_events",
        {
            "mode": "manual",
            "event_ids": EVENT_IDS[:2],
        },
    ),
    (
        "space_teaser",
        {
            "slugs": SPACE_SLUGS,
        },
    ),
    (
        "join_cta",
        {
            "title": "申请加入会员空间",
            "description": "提交企业资料后由会员服务团队联系，完成资格确认即可使用空间与资源对接服务。",
            "button_text": "立即申请",
        },
    ),
]
