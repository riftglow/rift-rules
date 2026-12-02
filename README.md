# rift-rules

Rift（Android 代理客户端）的规则数据仓：每天用 GitHub Actions 编译一次，
产物放在 `srs` 分支根目录，供 Rift 的“路由资源更新”直接下载。

## 产物（`srs` 分支）

| 文件 | 内容 |
|---|---|
| `geosite-cn.srs` | 合并表：MetaCubeX cn ∪ SagerNet cn ∪ 自有补充（`sources/cn-extra.txt`） |
| `geoip-cn.srs` | 镜像 Loyalsoldier `release/srs/cn.srs` |
| `geosite-category-ads-all.srs` | 镜像 SagerNet 现用文件 |
| `geosite-<分类>.srs`（21 个） | 服务地图：google / meta / tiktok / disney / twitter / telegram / netflix / discord / twitch / spotify / apple / microsoft / amazon / openai / github / cloudflare / zoom / reddit / pinterest / linkedin / line，各镜像 SagerNet 同名文件，每周同步一次 |
| `proxy-apps.txt` | 预设应用清单：v2rayNG 上游包名表 ∪ 自有补充（`sources/proxy-apps-extra.txt`）− 屏蔽表（`sources/proxy-apps-blocklist.txt`），供 Rift 自动选择“全部常用”用 |

合并表只做并集、不做剪枝：两家全保留、零回归。文件约 460 KB，
sing-box 1.15 可直接读取（SRS v2）。

## 数据来源与致谢

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（cn 域名表）
- [SagerNet/sing-geosite](https://github.com/SagerNet/sing-geosite)（cn 域名表、ads 表、21 个服务地图分类表）
- [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip)（CN IP 段，数据来自高依凡）
- [2dust/v2rayNG](https://github.com/2dust/v2rayNG)（预设应用包名表，GPL-3.0，每周同步一次）
- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) 与
  [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list)
  （上游数据源）

编译用官方 sing-box 二进制，版本钉死在 `v1.15.0-alpha.13`（与 Rift 核心一致）。

## 补充域名

想加域名：往 `sources/cn-extra.txt` 里加一行（`#` 注释），下次定时运行即进表。
只加实测需要的，不要批量抄。

## 预设应用清单

`proxy-apps.txt` 是 Rift 按应用代理“自动选择”的“全部常用”预设来源：

- 上游：`sources/proxy-apps-upstream.txt`（v2rayNG 的包名表，每周由
  `.github/workflows/sync-proxy-apps.yml` 同步一次，有变化才提交）；
- 补充：`sources/proxy-apps-extra.txt`（上游漏的、实测需要的应用，一行一个）；
- 屏蔽：`sources/proxy-apps-blocklist.txt`（代理/VPN 类应用本身，永不进表，
  免得把它们的隧道再套一层代理；想走代理可以手工勾）。

合并（去重、排序、校验）在每日构建里做，产物随规则一起发到 `srs` 分支。

## 说明

本仓只有公开的规则数据与编译脚本，没有任何用户隐私。
工作流见 `.github/workflows/build-rules.yml`；任一验证关卡失败即不提交，
旧文件保留。服务地图的 21 个文件由 `.github/workflows/sync-service-map.yml`
每周一同步一次（校验脚本 `scripts/validate_srs.py`，大小下限 32 B——
zoom 仅 69 B 是合法小文件）。
