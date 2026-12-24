#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成 update/version.json 并摆放 APK。

用法:
  python release/make_manifest.py <versionName> <versionCode> <apk路径> [--base-url URL]

示例:
  python release/make_manifest.py 0.1.1 2 dist/紫金校园通-0.1.1.apk ^
    --base-url https://example.com/zijin/
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("version_code", type=int)
    ap.add_argument("apk")
    ap.add_argument(
        "--base-url",
        default=os.environ.get("ZIJIN_BASE_URL", "https://<你的域名>/zijin/"),
        help="托管根地址，以 / 结尾；也可用环境变量 ZIJIN_BASE_URL 指定",
    )
    ap.add_argument("--notes", default="本次更新修复若干问题，优化教务连接与课程表加载")
    ap.add_argument("--min-supported", type=int, default=1)
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args()

    apk = os.path.abspath(args.apk)
    if not os.path.exists(apk):
        sys.exit(f"找不到 APK: {apk}")

    with open(apk, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    size = len(data)

    base = args.base_url
    if not base.endswith("/"):
        base = base + "/"
    file_name = f"zijin-campus-{args.version}-arm64.apk"
    out_dir = os.path.join(os.path.dirname(__file__), "apk")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, file_name)
    shutil.copyfile(apk, dst)

    manifest = {
        "schema": 1,
        "version": args.version,
        "versionCode": args.version_code,
        "date": args.date,
        "size": size,
        "sha256": sha,
        "apk_url": base + "apk/" + file_name,
        "notes": [x.strip() for x in args.notes.replace("；", ";").split(";") if x.strip()],
        "minSupportedVersionCode": args.min_supported,
    }
    out = os.path.join(os.path.dirname(__file__), "version.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"APK  : {dst}  ({size} 字节)")
    print(f"SHA  : {sha}")
    print(f"清单 : {out}")
    print(f"地址 : {base}version.json")


if __name__ == "__main__":
    main()
