# 冷却触发器语义审计

> 工具：`tools/verify_cooldown_semantics.py`  
> 规则：`had_country_flag = { flag = X days = N }` 表示“flag X 最后一次设置至少在 N 天前”，冷却必须写成 `OR = { NOT = { has_country_flag = X } had_country_flag = { flag = X days = N } }`；禁止 `NOT = { had_country_flag = { ... } }` 反转写法。

- 扫描文件：225 个事件/决议文件
- 检查的冷却 flag：253 个
- 反转触发器：0 处
- 错误：0 条

## 结果

- 所有 `*_cd*` 冷却 flag 均使用正确的 `OR` 语义，且每次 `set_country_flag` 前均有 `clr_country_flag`。
