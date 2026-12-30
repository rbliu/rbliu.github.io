# 近地小行星月度统计

[微信小程序](wechat/README.md)随月度数据打包，内置与网页相同的月度快照。上传开发版需单独启用，审核和公开发布由管理员操作。

[查看交互图表](https://rbliu.github.io/nea/) · [查看工作流](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-monthly.yml)

## 数据与范围

数据来自 Minor Planet Center 的 [Aten](https://www.minorplanetcenter.net/iau/lists/Atens.html)、[Apollo](https://www.minorplanetcenter.net/iau/lists/Apollos.html)、[Amor](https://www.minorplanetcenter.net/iau/lists/Amors.html) 三张目录。按 MPC 的 Discovery date, site and discoverer(s) 统计。Aten 原表含 Atira，近地彗星不在统计内。使用 [NASA CNEOS 的分类定义](https://cneos.jpl.nasa.gov/about/neo_groups.html)。统计起点为 1898 年 8 月。按北京时间确定已结束的自然月，MPC 原始发现日不做时区转换。目录更新、追认和轨道重分类会导致历史累计数变动。历史视图按当前目录回算，先前的发布版本可在 Git 记录中查看。

## 归属规则

每颗天体只计一次。按临时编号检查重复。跨表冲突时终止并重新下载整组。按 [rules.json](rules.json) 依次使用特定天体和台站的例外、明确项目名称、已登记的台站与原始署名组合。台站代码保留前导零。原始台站字段有时与最终发现权不同，例如 2018 RW7 原表列 G96，但 [MPC 正式发现记录](https://www.minorplanetcenter.net/iau/lists/NumberedMPs565001.html) 为盱眙 PMO。已编号天体可查 [MPC 发现权说明](https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/discoveries-and-credit/)；未编号归属可能修订。

按项目主导国合计，欧洲整体包含英国、ESA 及西班牙 Y89，俄罗斯单列。MAPS 归欧洲，ATLAS 的智利、南非和夏威夷设备归美国，Teide 分站归欧洲。E12 按 Catalina 南天项目归美国。MOSS 和 IRAS 归国际合作。自 v1.1.0 起，无法核实项目主导国时，按发现台站所在地归类。W76 的 2025 WF 归智利。CFHT（T14）按观测团队归美国。台址采用 [MPEC Watch](https://sbnmpc.astro.umd.edu/mpecwatch/obs.html) 的固定台站表，291 和 691 由 [Spacewatch](https://spacewatch.lpl.arizona.edu/telescopes) 补齐。只有主导国和台址均不可核实时才列待核实。此归类是研究口径，不代表 MPC 发布的国家排名。新增或修订规则须更新版本、列明依据、核对历史变化。新署名依次匹配已知项目与 site_regions，保留 SQLite 的 via=site 以供复查。

## 如何复算

在仓库根目录使用 Python 3.11+ 及 curl。首次执行将下载三表，第二条命令可用同一份原表离线复算。原表和 SQLite 放在站点之外。

```sh
python3 _nea/update.py --source ../raw --db ../nea.sqlite
python3 _nea/update.py --offline --source ../raw --db ../nea.sqlite
python3 -m unittest discover -s _nea
```

用 `--through YYYY-MM --output ../check.json` 输出历史月份。SQLite 表 discovery 含完整目录及归属，每个快照一库，查询需限制 date。metadata 保留目录发布日期、截止日和版本。公开数据只有分组统计，nea/data.json 中 months 的结构是月份、归属、台站、[Aten, Apollo, Amor] 三类的**当月增量**。缺失月为零。网页按截止月累加，可切换到从当年一月开始计算。按发现数降序，同数同名次。总数包含单列项目。支持用 ?month=2026-11&mode=year&lang=en&scale=linear 分享筛选结果。

GitHub Actions 每月 1 日 03:23 UTC 执行，支持手动重跑。仅提交 nea/data.json，然后调用 Pages 构建接口。任一下载、表头、时间戳、去重或校验失败时不提交新数据。目录尚未更新时保留最近可用月份，禁止把旧值标为新月。
