# 首页内容区块字段说明（S4-SITE-006）

首页复用通用内容表 `site_page` / `site_block`：页面 `slug='home'`、`page_type='home'`，
内容按区块拆成 5 行 `site_block`，`payload` 为 jsonb。payload 的结构、长度与必填规则
只在 `app/site/home/blocks.py` 实现一次，种子脚本与 API 共用 `validate_home_block()`。

## 一、公共约定

| 项 | 约定 |
| --- | --- |
| 公共字段 | 两张表都含 `id(UUID)`、`org_id`、`site_id`、`created_at`、`created_by`、`updated_at`、`deleted_at` |
| block_type | `hero` / `highlight_stats` / `featured_events` / `space_teaser` / `join_cta`，库层 CHECK 兜底 |
| 默认排序 | `HOME_BLOCK_ORDER = {hero:10, highlight_stats:20, featured_events:30, space_teaser:40, join_cta:50}`，间隔 10 便于插位 |
| 文案计长 | 所有文案字段先 `strip_whitespace` 再去首尾空白后计长，纯空格等于空内容 |
| 未知字段 | 区块组拒绝未声明字段，报 `{block_type} 组不接受未知字段：<字段名>` |
| 错误结构 | 统一 `{block_type, loc, code, message}`，`loc` 为点号路径（`items.2`、`primary_button.url`），`code` 为 pydantic 原码 |

## 二、5 种 payload

### 1. hero（首屏横幅）

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| block_type | Literal["hero"] | 是 | 固定值 |
| title | string | 是 | 1–24 字 |
| subtitle | string \| null | 否 | ≤60 字，可为空 |
| bg_media_id | string(UUID) | 是 | 媒体库 media_id，必须是 UUID |
| primary_button | `{text, url}` | 是 | text 1–8 字，url 必须 http(s) 绝对地址 |
| secondary_button | `{text, url}` \| null | 否 | 同上 |

```json
{"block_type":"hero","title":"示例科技会员空间产业资源连接服务平台",
 "subtitle":"面向成长型企业的会员制商务空间。","bg_media_id":"cf7a8b9c-0dbe-4f60-8132-556677889900",
 "primary_button":{"text":"预约参观","url":"https://example.com/visit"},
 "secondary_button":{"text":"了解会员权益","url":"https://example.com/membership"}}
```

### 2. highlight_stats（亮点数字）

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| block_type | Literal["highlight_stats"] | 是 | 固定值 |
| items | array | 是 | 3–6 项 |
| items[].label | string | 是 | 1–20 字 |
| items[].value | int \| null | 否 | ≥0；人工填写的公开数字 |
| items[].unit | string | 是 | 1–8 字 |
| items[].source_note | string | 是 | 1–80 字，数据来源说明 |
| items[].stat_ref | string \| null | 否 | `^[a-z][a-z0-9_]{0,63}$`，产业方向统计接口的字段名 |

`value` 与 `stat_ref` 二选一必填：两项都为空时该项校验失败，错误定位到 `items.<下标>`，
消息为「value 与 stat_ref 至少填一个」；`value` 为空时前端必须按 `stat_ref` 取接口值渲染，不得兜底为 0。

### 3. featured_events（推荐活动）

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| block_type | Literal["featured_events"] | 是 | 固定值 |
| mode | "manual" \| "auto" | 是 | 手选 / 自动 |
| event_ids | array[string] | 否 | 元素为活动 UUID、不重复 |

- manual：0–3 个手选活动 ID；
- auto：自动取最近 3 场公开活动，`event_ids` 必须为空，带值即报错（防止切换模式后残留旧手选）。

### 4. space_teaser（空间推荐位）

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| block_type | Literal["space_teaser"] | 是 | 固定值 |
| slugs | array[string] | 是 | 2–4 个，`^[a-z0-9][a-z0-9-]{0,63}$`，不重复 |

### 5. join_cta（入会引导）

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| block_type | Literal["join_cta"] | 是 | 固定值 |
| title | string | 是 | 1–30 字 |
| description | string | 是 | 1–120 字 |
| button_text | string | 是 | 1–12 字 |

## 三、错误示例（由 validate_home_block 实际抛出）

1. 主标题 25 字：
   `{'block_type': 'hero', 'loc': 'title', 'code': 'string_too_long', 'message': '...string_too_long...24...'}`
2. highlight_stats 第 3 项两者皆空：
   `{'block_type': 'highlight_stats', 'loc': 'items.2', 'code': 'value_error', 'message': 'Value error, value 与 stat_ref 至少填一个...'}`
3. auto 模式仍带手选：
   `{'block_type': 'featured_events', 'loc': '', 'code': 'value_error', 'message': 'Value error, auto 模式不得携带 event_ids，请先清空手选再切换'}`

## 四、默认排序与写入路径

- 默认顺序：hero(10) → highlight_stats(20) → featured_events(30) → space_teaser(40) → join_cta(50)；
- 写入路径：`validate_home_block(block_type, payload)` → `SiteBlock`，首页区块只经种子脚本与 API 写入，裸 SQL 绕过校验不在支持范围；
- 库层只守两条硬边界：`block_type IN (...)` 与 `jsonb_typeof(payload) = 'object'`，长度规则不复制到 DB，改长度只改 schema 一处。
