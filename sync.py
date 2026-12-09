#!/usr/bin/env python3
"""自动同步 i短剧 插件订阅：拉官方源 + 第三方源，按 ID 去重合并。

同 ID 规则：官方版本优先；第三方版本更高时用第三方（见日志 NEWER）。
同名不同 ID：保留全部，自动加来源后缀区分（官方源/第三方版/域名）。
输出：subscription-clean.json, subscription-merged.json, subscription.json(同clean)，sync-log.md
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))

OFFICIAL_URL = "https://my-name-is-alan.github.io/idj-plugins/subscription.json"
THIRD_URL = "https://sunjun0621.github.io/idj-plugins/subscription.json"
THIRD_ALL_URL = "https://sunjun0621.github.io/idj-plugins/subscription-all.json"
OFFICIAL_BASE = "https://my-name-is-alan.github.io/idj-plugins/"
THIRD_BASE = "https://sunjun0621.github.io/idj-plugins/"

RENAME = {
    "com.idj.ext.6789ysw": "6789影视（6789ysw.com）",
    "com.idj.ext.6789zz": "6789影视（6789zz.com）",
    "com.idj.bundled.91duanju": "91短剧（bundled）",
    "com.idj.ext.dj91": "91短剧（dj91）",
    "com.iduanju.hp.drama91": "91短剧（官方HP）",
    "com.idj.ext.hgdj58": "黄果短剧（hgdj58）",
    "com.idj.ext.huangguo": "黄果短剧（huangguoai）",
    "com.iduanju.huangguo": "黄果短剧（官方）",
    "com.idj.ext.jinguoduanju": "禁果短剧（主站）",
    "com.idj.ext.jinguojg": "禁果短剧（play站）",
    "com.idj.ext.supjav": "SupJav（免验证版）",
    "com.iduanju.hp.supjav": "SupJav（官方HP）",
    "com.idj.ext.xhamster": "xHamster（摸站版）",
    "com.iduanju.hp.xhamster": "xHamster（官方HP）",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 iduanju-sync"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def abs_manifest(base, m):
    if m.startswith("http"):
        return m
    return base + m.lstrip("/")


def to_abs(base, p, source):
    out = {
        "id": p["id"],
        "name": p["name"],
        "version": str(p.get("version", "")),
        "type": p.get("type", "video"),
        "adult": bool(p.get("adult", False)),
    }
    if p.get("description"):
        out["description"] = p["description"]
    out["manifest"] = abs_manifest(base, p.get("manifest", ""))
    out["_source"] = source
    return out


def ver_key(v):
    parts = []
    for x in re.split(r"[^\d]+", str(v)):
        if x:
            parts.append(int(x))
    return parts


def main():
    log = []
    off = fetch(OFFICIAL_URL)["plugins"]
    try:
        ta = fetch(THIRD_ALL_URL)["plugins"]
        third_src = "third-all"
    except Exception as e:
        ta = fetch(THIRD_URL)["plugins"]
        third_src = "third-default"
        log.append(f"third-all 拉取失败，改用默认版：{e}")
    log.append(f"官方源：{len(off)} 条；第三方源（{third_src}）：{len(ta)} 条")

    merged, origin = {}, {}
    for p in off:
        a = to_abs(OFFICIAL_BASE, p, "official")
        merged[a["id"]] = a
        origin[a["id"]] = "official"
    for p in ta:
        a = to_abs(THIRD_BASE, p, "third")
        if a["id"] not in merged:
            merged[a["id"]] = a
            origin[a["id"]] = "third"
        elif ver_key(a["version"]) > ver_key(merged[a["id"]]["version"]):
            log.append(f"NEWER {a['id']}: official v{merged[a['id']]['version']} -> third v{a['version']}")
            merged[a["id"]] = a
            origin[a["id"]] = "third(同ID更新)"

    # 同名不同ID自动改名：按归一化名称分组，后缀标来源
    def norm(s):
        return re.sub(r"[\s\-_·┃|！!🔞🆕👑（(].*?[)）]?", "", s.lower()).strip()
    groups = {}
    for p in merged.values():
        groups.setdefault(norm(p["name"]), []).append(p)
    for key, items in groups.items():
        if len(items) < 2:
            continue
        for p in items:
            if p["name"] in RENAME.values():
                continue
            if p["_source"] == "official" and p["id"] not in RENAME:
                p["name"] = p["name"] + "（官方源）"
            elif p["_source"] == "third" and p["id"] not in RENAME:
                p["name"] = p["name"] + "（第三方版）"
    for pid, newname in RENAME.items():
        if pid in merged:
            merged[pid]["name"] = newname
    for p in merged.values():
        p.pop("_source", None)

    plugins = sorted(merged.values(), key=lambda x: (x["adult"], x["type"], x["name"]))
    clean = [p for p in plugins if not p["adult"]]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def dump(name, desc, items):
        obj = {"name": name, "description": desc, "plugins": items}
        with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    dump("subscription-merged.json",
         f"官方源 + 第三方源按 ID 去重合并，共 {len(plugins)} 条。同步时间：{now}", plugins)
    dump("subscription-clean.json",
         f"仅非18+精简版，共 {len(clean)} 条。同步时间：{now}", clean)
    dump("subscription.json",
         f"仅非18+精简版（默认订阅），共 {len(clean)} 条。同步时间：{now}", clean)

    # 镜像版：manifest 换成 jsDelivr，供国内网络访问
    HOST_MAP = {
        "my-name-is-alan.github.io/idj-plugins": "my-name-is-alan/idj-plugins",
        "sunjun0621.github.io/idj-plugins": "sunjun0621/idj-plugins",
    }

    def to_mirror(url):
        for host, repo in HOST_MAP.items():
            prefix = "https://" + host + "/"
            if url.startswith(prefix):
                return "https://cdn.jsdelivr.net/gh/" + repo + "@main/" + url[len(prefix):]
        return url

    def dump_mirror(name, desc, items):
        obj = {"name": name, "description": desc, "plugins":
               [dict(p, manifest=to_mirror(p["manifest"])) for p in items]}
        with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    dump_mirror("subscription-mirror.json",
                f"精简版镜像线路（jsDelivr），共 {len(clean)} 条。同步时间：{now}", clean)
    dump_mirror("subscription-merged-mirror.json",
                f"全量镜像线路（jsDelivr），共 {len(plugins)} 条。同步时间：{now}", plugins)

    log.append(f"合并后：{len(plugins)} 条；精简版：{len(clean)} 条；镜像版已生成；同步时间 {now}")
    with open(os.path.join(BASE, "sync-log.md"), "w", encoding="utf-8") as f:
        f.write("# 同步日志\n\n" + "\n".join(f"- {x}" for x in log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
