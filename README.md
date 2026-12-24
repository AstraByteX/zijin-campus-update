# 紫金校园通 · 更新通道

应用内更新的清单地址：`https://astrabytex.github.io/zijin-campus-update/version.json`

- `version.json`：最新版本清单（版本、versionCode、APK 大小与 sha256、更新说明）
- `apk/`：各版本安装包（文件名带版本号，旧版本保留不删）
- `.nojekyll`：GitHub Pages 需要，避免 Jekyll 处理文件
- `_headers`：Cloudflare Pages 的缓存头（GitHub Pages 不读取该文件）
- `PUBLISH.md`：发布手册（发版步骤、托管方式、注意事项）
- `make_manifest.py` / `verify_publish.py`：生成清单、部署后自检脚本

发布流程见 `PUBLISH.md`。
