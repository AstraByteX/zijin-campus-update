#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""紫金校园通 · 一键发布（0.8.0 起固定流程）。

用法:
  python release/publish.py <versionName> <versionCode> <apk路径> --notes "改动1；改动2"

做的事（与 0.8.0 手动验证过的流程完全一致）:
  1. make_manifest  生成 version.json 并把 APK 复制到 release/apk/
  2. git add + commit 到 release 仓库（本地 main）
  3. git push origin main（github 可达时）
  4. 轮询 GitHub Pages，直到线上 version.json / APK 的 size 与 sha256 与清单一致

失败时按原因给出下一步提示（例如网络不通时回退到网页上传）。
"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://astrabytex.github.io/zijin-campus-update/"
ROOT = os.path.dirname(HERE)


def run(cmd, cwd=None, check=True, capture=False):
    print("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, capture_output=capture or check, text=True, encoding="utf-8")
    out = (r.stdout or "") + (r.stderr or "")
    if check and r.returncode != 0:
        print(out)
        sys.exit(r.returncode)
    return out


def fetch_json(url):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "ZijinCampus-publish/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def verify(expect_version, expect_code, expect_size, expect_sha):
    try:
        m = fetch_json(BASE + "version.json")
    except Exception as e:  # noqa: BLE001
        return f"拉取 version.json 失败: {e}"
    if (m.get("version") != expect_version or m.get("versionCode") != expect_code
            or m.get("sha256") != expect_sha or m.get("size") != expect_size):
        return f"清单尚未更新: 线上 {m.get('version')} / code {m.get('versionCode')} / {m.get('sha256', '')[:12]}"
    apk_url = m["apk_url"]
    try:
        req = urllib.request.Request(apk_url, headers={"Cache-Control": "no-cache", "User-Agent": "ZijinCampus-publish/1"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except Exception as e:  # noqa: BLE001
        return f"下载 APK 失败: {e}"
    if len(data) != expect_size:
        return f"APK 大小不符: 线上 {len(data)} / 期望 {expect_size}"
    if hashlib.sha256(data).hexdigest() != expect_sha:
        return "APK sha256 不符"
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("version_code", type=int)
    ap.add_argument("apk")
    ap.add_argument("--notes", default="")
    ap.add_argument("--base-url", default=BASE)
    ap.add_argument("--skip-verify", action="store_true")
    ap.add_argument("--timeout", type=int, default=420)
    args = ap.parse_args()
    base = args.base_url if args.base_url.endswith("/") else args.base_url + "/"
    args.base_url = base

    apk = os.path.abspath(args.apk)
    if not os.path.exists(apk):
        sys.exit(f"找不到 APK: {apk}")

    # 1) 生成清单（复用 make_manifest.py）
    cmd = [sys.executable, os.path.join(HERE, "make_manifest.py"), args.version, str(args.version_code), apk,
           "--base-url", args.base_url]
    if args.notes.strip():
        cmd += ["--notes", args.notes]
    out = run(cmd)
    print(out.strip())

    manifest = json.load(open(os.path.join(HERE, "version.json"), encoding="utf-8"))
    sha = manifest["sha256"]
    size = manifest["size"]
    print(f"清单: {manifest['version']} (code {manifest['versionCode']}) size={size} sha256={sha[:16]}…")

    # 2) 检查是否已提交过同样内容
    rel_apk = f"apk/zijin-campus-{args.version}-arm64.apk"
    run(["git", "add", "version.json", rel_apk], cwd=HERE)
    staged = run(["git", "diff", "--cached", "--name-only"], cwd=HERE, capture=True).strip()
    if staged:
        run(["git", "commit", "-m", f"release: {args.version} (code {args.version_code})"], cwd=HERE)
    else:
        print("版本文件无变化，跳过提交")

    # 3) 推送（代理隧道偶发 502 / schannel 掉线，自动重试并交替 HTTP/1.1）
    ok = False
    max_attempts = 16
    for attempt in range(1, max_attempts + 1):
        git_cmd = ["git"]
        if attempt % 2 == 0:
            git_cmd += ["-c", "http.version=HTTP/1.1"]
        git_cmd += ["push", "origin", "main"]
        push = subprocess.run(git_cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8")
        if push.returncode == 0:
            ok = True
            break
        tail = (push.stdout + push.stderr).strip().splitlines()
        print(f"  push 第 {attempt}/{max_attempts} 次失败: {tail[-1] if tail else '未知错误'}，6 秒后重试…")
        time.sleep(6)
    if not ok:
        print(f"\n推送失败（已重试 {max_attempts} 次）：可在 release 目录手动执行 `git -c http.version=HTTP/1.1 push origin main`，"
              "仍不通时走 PUBLISH.md 的「方式 B：网页上传」。")
        sys.exit(1)
    print("已推送 origin/main")

    if args.skip_verify:
        return

    # 4) 等 Pages 重建后自检
    print("等待 GitHub Pages 重建并校验…")
    deadline = time.time() + args.timeout
    last = ""
    while time.time() < deadline:
        last = verify(args.version, args.version_code, size, sha)
        if not last:
            print(f"OK 线上 {args.version} / code {args.version_code} / size {size} / sha256 {sha[:16]}…")
            print(f"清单地址: {args.base_url}version.json")
            return
        print("  " + last)
        time.sleep(10)
    print(f"超时仍未校验通过: {last}")
    print("可稍后手动执行: python release/verify_publish.py " + args.base_url)
    sys.exit(1)


if __name__ == "__main__":
    main()
