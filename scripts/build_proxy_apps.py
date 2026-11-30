#!/usr/bin/env python3
"""Merge sources/proxy-apps-upstream.txt + sources/proxy-apps-extra.txt,
apply sources/proxy-apps-blocklist.txt, dedupe + sort -> proxy-apps.txt.

The product is the per-app preset ("全部常用") Rift's auto-select reads:
packages that need the proxy. The upstream list is v2rayNG's maintained
proxy_package_name (GPL-3.0); the extras are Rift's own verified gaps;
the blocklist keeps proxy/VPN apps themselves out (they run their own
tunnel — routing them through Rift would double-proxy).
"""
import re
import sys

PKG = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$")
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

with open("proxy-apps.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(merged)) + "\n")
print(f"upstream={len(upstream)} extra={len(extra)} blocked={len(blocked)} merged={len(merged)}")
