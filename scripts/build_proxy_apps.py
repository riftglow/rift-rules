#!/usr/bin/env python3
"""Merge sources/proxy-apps-upstream.txt + sources/proxy-apps-extra.txt,
apply sources/proxy-apps-blocklist.txt, categorise with
sources/proxy-apps-categories.txt -> proxy-apps.txt (tagged).

The product is the per-app preset list Rift's auto-select reads. The file
has one section per category, with the category name as the header:

    # comments
    <uncategorised packages, one per line>   <- master list only
    [社交]
    com.xxx
    ...

"全部常用" is every package in the file. A package with no category still
enters the file (master list only) and is listed in the build warnings, so
a weekly upstream addition never silently vanishes — it just waits for
someone to categorise it. The upstream list is v2rayNG's maintained
proxy_package_name (GPL-3.0); the extras are Rift's own verified gaps;
the blocklist keeps proxy/VPN apps themselves out (they run their own
tunnel — routing them through Rift would double-proxy) and also holds
the removals (dead / typo / system / Chinese apps) that must survive
the weekly upstream sync — upstream.txt itself is never edited by hand.
"""
import re
import sys

PKG = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$")
HEADER = re.compile(r"^\[(.+)\]$")
# Category order in the output file (and in Rift's picker). A section name
# not in this list is still emitted (after the known ones, in map order)
# with a warning, so a typo shows up instead of silently forking a category.
CATEGORY_ORDER = ["社交", "视频", "音乐", "搜索", "浏览器", "银行/金融", "虚拟货币",
                  "购物", "新闻", "邮件", "云盘/存储", "办公/学习", "出行/旅行",
                  "游戏", "工具", "健康"]
# Extras are the reason this file exists; the build must fail loudly
# if one of them ever goes missing (bad merge, bad upstream).
REQUIRED = [
    "com.facebook.aura",
    "com.google.android.apps.youtube.music",
    "com.ss.android.ugc.trill",
    "com.talkatone.android",
    "com.yahoo.mobile.client.android.mail",
    "com.zoho.mail",
    "com.UCMobile.intl",
    "com.microsoft.office.onenote",
    "com.google.android.apps.subscriptions.red",
    "ph.com.globe.globeonesuperapp",
]


def packages(path):
    out = set()
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.add(line)
    return out


def categories(path):
    """Sectioned map file -> (ordered section names, package -> category)."""
    order = []
    mapping = {}
    current = None
    for lineno, raw in enumerate(open(path, encoding="utf-8"), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = HEADER.match(line)
        if m:
            current = m.group(1).strip()
            if not current:
                print(f"{path}:{lineno}: empty category header", file=sys.stderr)
                sys.exit(1)
            if current in order:
                print(f"{path}:{lineno}: duplicate category {current!r}", file=sys.stderr)
                sys.exit(1)
            order.append(current)
            continue
        if current is None:
            print(f"{path}:{lineno}: package {line!r} before any category header",
                  file=sys.stderr)
            sys.exit(1)
        if not PKG.match(line):
            print(f"{path}:{lineno}: invalid package name: {line}", file=sys.stderr)
            sys.exit(1)
        if line in mapping:
            print(f"{path}:{lineno}: package {line} in two categories "
                  f"({mapping[line]!r} and {current!r})", file=sys.stderr)
            sys.exit(1)
        mapping[line] = current
    return order, mapping


upstream = packages("sources/proxy-apps-upstream.txt")
extra = packages("sources/proxy-apps-extra.txt")
blocked = packages("sources/proxy-apps-blocklist.txt")
merged = (upstream | extra) - blocked

bad = sorted(p for p in merged if not PKG.match(p))
if bad:
    print(f"invalid package names: {bad}", file=sys.stderr)
    sys.exit(1)
for p in REQUIRED:
    if p not in merged:
        print(f"missing required package: {p}", file=sys.stderr)
        sys.exit(1)
for p in blocked:
    if p in merged:
        print(f"blocked package leaked: {p}", file=sys.stderr)
        sys.exit(1)
if len(upstream) < 350:
    print(f"upstream count {len(upstream)} suspiciously low", file=sys.stderr)
    sys.exit(1)
if len(merged) < 400:
    print(f"merged count {len(merged)} suspiciously low", file=sys.stderr)
    sys.exit(1)

map_order, catmap = categories("sources/proxy-apps-categories.txt")
unknown = [c for c in map_order if c not in CATEGORY_ORDER]
if unknown:
    print(f"WARNING: unknown categories (not in CATEGORY_ORDER, emitted last): {unknown}")

uncategorised = sorted(p for p in merged if p not in catmap)
orphans = sorted(p for p in catmap if p not in merged)
if orphans:
    print(f"WARNING: {len(orphans)} map entries not in merged list (stale?): {orphans}")
if uncategorised:
    print(f"WARNING: {len(uncategorised)} uncategorised packages "
          f"(master list only, no category yet): {uncategorised}")

ordered_cats = [c for c in CATEGORY_ORDER if c in map_order]
ordered_cats += [c for c in map_order if c not in CATEGORY_ORDER]
by_cat = {c: sorted(p for p, cc in catmap.items() if cc == c and p in merged)
          for c in ordered_cats}

lines = []
lines.append("# proxy-apps.txt — generated by scripts/build_proxy_apps.py. Do not edit by hand.")
lines.append("# Format: '#' comments; '[category]' section headers (category display")
lines.append("# names, shown in Rift's auto-select); bare package lines before the first")
lines.append("# header are uncategorised: they are in the master list ('全部常用') only.")
lines.append("# Sources: proxy-apps-upstream.txt (v2rayNG, weekly sync) +")
lines.append("# proxy-apps-extra.txt - proxy-apps-blocklist.txt, categorised by")
lines.append("# proxy-apps-categories.txt.")
lines.extend(uncategorised)
for cat in ordered_cats:
    pkgs = by_cat[cat]
    if not pkgs:
        continue
    lines.append(f"[{cat}]")
    lines.extend(pkgs)

with open("proxy-apps.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"upstream={len(upstream)} extra={len(extra)} blocked={len(blocked)} "
      f"merged={len(merged)} categorised={len(merged) - len(uncategorised)} "
      f"uncategorised={len(uncategorised)} sections={len([c for c in ordered_cats if by_cat[c]])}")
