"""首页内容区块：payload schema、默认排序与示例种子数据。"""

from app.site.home.blocks import (
    BLOCK_MODELS,
    HOME_BLOCK_ORDER,
    FeaturedEventsBlock,
    HeroBlock,
    HighlightStatsBlock,
    JoinCtaBlock,
    SpaceTeaserBlock,
    errors_as_dicts,
    validate_home_block,
)

__all__ = [
    "BLOCK_MODELS",
    "HOME_BLOCK_ORDER",
    "FeaturedEventsBlock",
    "HeroBlock",
    "HighlightStatsBlock",
    "JoinCtaBlock",
    "SpaceTeaserBlock",
    "errors_as_dicts",
    "validate_home_block",
]
