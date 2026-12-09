# i短剧订阅托管（one9527art）

- `subscription.json` / `subscription-clean.json`：精简版（仅非18+）
- `subscription-merged.json`：去重合并全量版（官方源 + 第三方源按 ID 去重）
- `sync.py`：自动同步脚本（本地运行或 Actions 均可）
- `sync-log.md`：每次同步的条数记录

## 订阅地址（开启 Pages 后）

- 精简版：https://one9527art.github.io/idj-subscription/subscription.json
- 全量版：https://one9527art.github.io/idj-subscription/subscription-merged.json

开启方法：Settings -> Pages -> Source 选 Deploy from a branch / main / (root) -> Save，等 1-2 分钟。

## 自动同步（已配置）

`.github/workflows/sync-subscription.yml` 每天北京时间 09:00 自动运行 `sync.py`：
拉官方源 + 第三方全量源 -> 同 ID 取官方版本（第三方更高时用第三方）-> 同名不同站自动加后缀区分 -> 写回三个 JSON 并推送。
无变化时自动跳过提交。也可以在 Actions 页面点 Run workflow 手动同步。

同步后在 App「我的 -> 插件管理」点刷新订阅即可看到新增插件（链接不变）。

## 说明

本仓库只托管订阅清单 JSON，插件包本体仍指向原作者地址：
- https://my-name-is-alan.github.io/idj-plugins/packages/
- https://sunjun0621.github.io/idj-plugins/packages/

原作者更新插件包后无需改清单即可下载新版；新增/删减插件由上面的自动同步处理。
