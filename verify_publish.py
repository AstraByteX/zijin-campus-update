#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""部署后自检：清单可访问、字段完整、APK 的 sha256 与清单一致。

用法:
  python release/verify_publish.py https://<用户名>.github.io/<仓库名>/
  python release/verify_publish.py https://<项目名>.pages.dev/
"""
import hashlib
import json
import sys
import urllib.request

UA = "ZijinCampus/0.1 (publish-verify)"
REQUIRED = ("version", "versionCode", "apk_url", "sha256", "size")


def fetch(url, head=False):
    req = urllib.request.Request(
        url,
        method="HEAD" if head else "GET",
        headers={"User-Agent": UA, "Cache-Control": "no-cache"},
    )
    return urllib.request.urlopen(req, timeout=20)


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python release/verify_publish.py <托管根地址>")
    base = sys.argv[1].rstrip("/") + "/"
    url = base + "version.json"
    print(f"[1/3] 拉取 {url}")
    with fetch(url) as r:
        print(f"      HTTP {r.status}  content-type={r.headers.get('Content-Type')}")
        raw = r.read()
    m = json.loads(raw.decode("utf-8"))
    for k in REQUIRED:
        if k not in m:
            sys.exit(f"      ! 清单缺少字段: {k}")
    print(f"      version={m['version']}  versionCode={m['versionCode']}  size={m['size']}")

    apk_url = m["apk_url"]
    if "://example.com" in apk_url or not apk_url.startswith("http"):
        apk_url = base + "apk/" + apk_url.rsplit("/", 1)[-1]
    print(f"[2/3] 下载 {apk_url}")
    with fetch(apk_url) as r:
        print(f"      HTTP {r.status}  content-type={r.headers.get('Content-Type')}")
        apk = r.read()

    print("[3/3] 校验 size 与 sha256")
    if len(apk) != m["size"]:
        sys.exit(f"      ! 大小不符: 实际 {len(apk)} / 清单 {m['size']}")
    sha = hashlib.sha256(apk).hexdigest()
    if sha != m["sha256"]:
        sys.exit(f"      ! sha256 不符:\n        实际 {sha}\n        清单 {m['sha256']}")
    print(f"      OK  size={len(apk)}  sha256={sha[:16]}…")
    print("\n全部通过，可以把这个地址填进 build.gradle.kts 的 UPDATE_MANIFEST_URL。")
    print(f"  {url}")


if __name__ == "__main__":
    main()
