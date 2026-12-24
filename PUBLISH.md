# 紫金校园通 · 更新发布手册

更新检测只认一个地址：`<托管根>/version.json`。清单与 APK 必须放在**同一个域名、同一个根目录**下。
当前托管根：`https://astrabytex.github.io/zijin-campus-update/`（GitHub Pages，仓库 `AstraByteX/zijin-campus-update` 的 `main` 分支）。

```
<托管根>/
├── version.json
├── .nojekyll                 # GitHub Pages 需要，避免 Jekyll 忽略文件
├── _headers                  # Cloudflare Pages 缓存头（GitHub Pages 不读）
├── README.md / PUBLISH.md
├── make_manifest.py / verify_publish.py
└── apk/
    └── zijin-campus-0.1.0-arm64.apk
```

## 1. 生成清单

```bash
cd ZijinCampus
python release/make_manifest.py 0.7.2 18 "dist/紫金校园通-0.7.2.apk" \
  --base-url "https://astrabytex.github.io/zijin-campus-update/" \
  --notes "修复 AI 助手输入条位置；修复输入框光标跳动"
```

脚本会：复制 APK 到 `release/apk/zijin-campus-<version>-arm64.apk`，计算 size 与 sha256，
写出 `release/version.json`。`--notes` 用 `;` 或 `；` 分隔多条，逐条写入 `notes` 数组。

`--base-url` 必须 **以 `/` 结尾**；不填则取环境变量 `ZIJIN_BASE_URL`。

## 2. 上传（GitHub Pages，当前使用）

仓库：`AstraByteX/zijin-campus-update`，Public，Pages 源为 `main` 分支 `/` 根目录。
每次发版需要更新两处：`version.json` 与 `apk/zijin-campus-<ver>-arm64.apk`。

**方式 A（默认，0.8.0 起固定用这个）：一键脚本 `publish.py`**

```bash
cd ZijinCampus
python release/publish.py 0.8.0 19 "dist/紫金校园通-0.8.0.apk" --notes "改动1；改动2"
```

`publish.py` 按 0.8.0 手动验证过的顺序一次做完：`make_manifest` 生成清单 → 复制 APK 到 `release/apk/` →
`git add` + `git commit` → `git push origin main` → 轮询 GitHub Pages 直到线上 `version.json` 与 APK 的
size / sha256 与清单完全一致。全部通过打印 `OK 线上 …` 并退出 0；超时或网络不通会打印原因并以非 0 退出（回退方式 B）。
`--skip-verify` 可只发不等，`--timeout` 可调等待秒数（默认 420）。

> 只要本机 `git` 能直连 github（`git ls-remote origin` 能返回）就走这条，**不要再手工网页上传**。

**方式 A′：手动 git push（脚本不可用时的等价步骤）**

```bash
cd ZijinCampus/release
git add version.json apk/zijin-campus-<ver>-arm64.apk
git commit -m "release: <ver> (code <n>) - <摘要>"
git push origin main
```

**方式 B：GitHub 网页上传（仅当本机完全连不上 github 时兜底，0.7.1、0.7.2 用过）**

1. 浏览器登录 GitHub，打开 `https://github.com/AstraByteX/zijin-campus-update/upload/main/apk` 上传 APK（提交到 `main`，提交说明如 `release: apk <ver> (code <n>, arm64)`）。
2. 打开 `https://github.com/AstraByteX/zijin-campus-update/upload/main` 上传 `version.json`（提交说明如 `release: manifest <ver> (code <n>)`）。
3. 等 Pages 重建（1–3 分钟），做第 3 步自检。
4. 注意：网页上传后本地仓库与远端是「不同 commit、相同内容树」，按第 4 节对齐本地，避免下次 push 冲突。

**方式 C：GitHub REST API（有 token 时）**

`PUT /repos/AstraByteX/zijin-campus-update/contents/<path>`，body 为 `message` + base64 的 `content` + 已有文件的 `sha`（新建 APK 可不带 sha）。

### 关于缓存（重要）

- GitHub Pages **不读取** `_headers`：实际响应 `version.json` 只有 `Cache-Control: max-age=600`（APK 同）。客户端 `UpdateService` 请求清单时已带 `Cache-Control: no-cache` 强制回源，通常能立即看到新版本；若个别网络/CDN 仍缓存，最多等 10 分钟。
- `_headers` 里的 `no-store` / `/apk/*` 强缓存只在 Cloudflare Pages 生效。`_headers` 本身会被 GitHub Pages 当普通文件公开访问，不影响功能。
- 想服务器端保证清单不缓存：改用 Cloudflare Pages 或自定义域名。

### Cloudflare Pages 镜像（可选，国内访问更稳，目前未启用）

1. 登录 Cloudflare → Workers & Pages → Create → Pages → **Direct Upload**。
2. 上传 `release/` 文件夹（含 `version.json`、`_headers`、`apk/`），项目名如 `zijin-campus`。
3. 部署完成后地址为 `https://zijin-campus.pages.dev/version.json`；此时 `_headers` 生效：`version.json` 不缓存，`/apk/*` 强缓存 1 年（每次发版文件名带版本号，旧版本保留不删）。
4. 若启用镜像，客户端 `UPDATE_MANIFEST_URL` 需改指向镜像并重新构建发布；注意清单的 `apk_url` 必须与清单同源（客户端 `isTrustedApkUrl` 校验同 scheme + host + port）。

> 不要把 `release/` 推到 GitHub 后用 Cloudflare Pages Git 集成自动构建：私有辅助文件也会一起公开，且每次推送都会触发部署。用 Direct Upload 或自定义域名即可。

## 3. 部署后自检

```bash
python release/verify_publish.py https://astrabytex.github.io/zijin-campus-update/
```

依次检查：清单 200 且是 `application/json` → 字段齐全 → 下载 APK → size 与 sha256 与清单一致。
网络慢导致第 3 步超时时，可以手动核对：

```bash
curl -s -H "Cache-Control: no-cache" https://astrabytex.github.io/zijin-campus-update/version.json
curl -sI https://astrabytex.github.io/zijin-campus-update/apk/zijin-campus-<ver>-arm64.apk   # Content-Length 应等于清单 size
# 或走 API 核对 blob sha：GET https://api.github.com/repos/AstraByteX/zijin-campus-update/contents/apk/zijin-campus-<ver>-arm64.apk
```

客户端清单地址只在 `app/build.gradle.kts` 的 `UPDATE_MANIFEST_URL` 一处配置（debug 与 release 共用），改域名只需改这一处。

## 4. 发版清单（每次照做）

- [ ] 改 `app/build.gradle.kts` 的 `versionCode`（+1）与 `versionName`
- [ ] 构建 release：`gradle --no-daemon assembleRelease`，复制到 `dist/紫金校园通-<ver>.apk`
- [ ] 验签：`apksigner verify --print-certs dist/紫金校园通-<ver>.apk`（证书 SHA-256 应为 `8504618b…9267d`）
- [ ] **一条命令发布**：`python release/publish.py <ver> <code> dist/紫金校园通-<ver>.apk --notes "..."`（内部已含 make_manifest + commit + push + 线上校验）
- [ ] 看到 `OK 线上 <ver> …` 即发布完成；若脚本报推送失败，再走 PUBLISH.md 方式 B 网页上传，并按第 2 节对齐本地
- [ ] 装旧版手机点「检查更新」，确认能弹「发现新版本」并走完安装（`versionCode` 必须大于旧版）

## 5. 注意事项

- **不要复用** `eval.rimurutempest.me`（原青课作者的私有服务器）。
- `versionCode` 是唯一比较依据，必须严格递增（回退或相同都会被判「已是最新」）。
- 签名必须始终是 `app/keystore/zijin-release.jks`（release 构建通过环境变量 `ZIJIN_STORE_PASSWORD` / `ZIJIN_KEY_PASSWORD` 提供口令，无默认口令）；换签名会导致覆盖安装失败。
- 过去被 git 忽略的 `PUBLISH.md`、`make_manifest.py`、`verify_publish.py` 现已纳入 `release/` 版本管理并公开；没有敏感信息，不要往里写 token 或口令。
- 给用户看的内容只有 `version.json` 的 `notes`；每次发版把用户可感知的改动写清楚。
- `version.json` 的 `minSupportedVersionCode` 高于本机时，客户端强制更新且不允许跳过；发常规版本保持 1 即可。
- 更新检测失败（离线 / 被墙 / 清单 404）必须静默，只在用户手动点「检查更新」时才提示失败。
