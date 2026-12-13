-- AC4 通用查询：按 site_page.slug='home' 关联读出 site_block，只取 block_type 与 sort_order，不解析 JSONB。
-- 用法：psql "$HOME_DB_DSN" -f verify/home_blocks.sql；预期 5 行，sort_order 10/20/30/40/50 严格递增。
SELECT b.block_type, b.sort_order
FROM site_block AS b
JOIN site_page AS p ON p.id = b.page_id
WHERE p.slug = 'home'
  AND p.deleted_at IS NULL
  AND b.deleted_at IS NULL
ORDER BY b.sort_order;

SELECT count(*) AS block_count
FROM site_block AS b
JOIN site_page AS p ON p.id = b.page_id
WHERE p.slug = 'home'
  AND p.deleted_at IS NULL
  AND b.deleted_at IS NULL;
