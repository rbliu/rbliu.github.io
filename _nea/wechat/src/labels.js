'use strict'

// Same display names as the NEA website. Attribution is resolved upstream.
const names = {'美国':'United States','欧洲':'Europe','中国':'China','日本':'Japan','俄罗斯':'Russia',
    '巴西':'Brazil','澳大利亚':'Australia','南非':'South Africa','智利':'Chile','阿根廷':'Argentina',
    "亚美尼亚": "Armenia", "格鲁吉亚": "Georgia", "蒙古国": "Mongolia", "摩洛哥": "Morocco", "纳米比亚": "Namibia", "阿尔及利亚": "Algeria", "阿塞拜疆": "Azerbaijan", "玻利维亚": "Bolivia", "哥伦比亚": "Colombia", "古巴": "Cuba", "厄瓜多尔": "Ecuador", "埃及": "Egypt", "印度": "India", "印度尼西亚": "Indonesia", "以色列": "Israel", "哈萨克斯坦": "Kazakhstan", "马达加斯加": "Madagascar", "马来西亚": "Malaysia", "墨西哥": "Mexico", "新西兰": "New Zealand", "阿曼": "Oman", "巴基斯坦": "Pakistan", "秘鲁": "Peru", "沙特阿拉伯": "Saudi Arabia", "塔吉克斯坦": "Tajikistan", "泰国": "Thailand", "土耳其": "Turkey", "阿联酋": "United Arab Emirates", "乌拉圭": "Uruguay", "乌兹别克斯坦": "Uzbekistan", "委内瑞拉": "Venezuela",
    '韩国':'South Korea','加拿大':'Canada','国际合作':'International','待核实':'Unassigned'};

const zh = {
  title: '近地小行星发现统计', lang: 'EN', all: '历年累计', year: '当年累计', unit: '颗',
  allHead: '全球累计发现', yearHead: '全球当年累计发现', added: '当月新增', through: '截至',
  latest: '最新', previous: '上个月', next: '下个月', month: '选择截止年月',
  pending: '上月数据尚未发布，当前版本最新月份为 ', missing: '所选月份暂不可用，已显示最新可用月份。',
  rank: '发现排名', region: '主导国或地区', count: '数量', share: '占比',
  linear: '线性', log: '对数', more: '点击查看台站明细', stations: 'MPC 台站代码及常见署名',
  outside: '计入全球总数，不参与排名', empty: '所选时段没有可排名的发现记录。',
  method: '数据来源与统计口径', rules: '归属规则', catalog: '目录更新',
  notes: [
    '数据来自小行星中心（MPC）的 Aten、Apollo、Amor 目录。Aten 含 Atira，统计不含近地彗星。按原始发现日期逐颗计数。',
    '历年累计始于 1898 年 8 月，当年累计始于所选年份的 1 月，均统计至所选月末。北京时间每月更新，历史数据会随目录修订。',
    '按巡天项目主导国或地区归属。主导国无法核实时按发现台站所在地统计。欧洲合并，含英国和 ESA，俄罗斯单列。国际合作与待核实记录计入全球总数，单列且不参加排名。',
    '排名按发现数降序，同数并列。占比以全球总数为分母。对数条长按 log₁₀(1 + 数量) 绘制，线性条长与数量成正比。此排名由本项目整理，非 MPC 官方国别排名。'
  ],
  poster: '查看长图', csv: '发送 CSV', send: '分享', fail: '导出失败，请重试',
  unsupported: '请升级微信后再试', units: '近地小行星', scale: '刻度', csvDate: '截止日期', period: '统计范围',
  csvRank: '排名', global: '全球总计', latestNote: '查看最新数据'
}
const en = {
  title: 'NEA discoveries', lang: '中文', all: 'All time', year: 'Year to date', unit: 'NEAs',
  allHead: 'Global discoveries', yearHead: 'Global discoveries this year', added: 'New', through: 'Through',
  latest: 'Latest', previous: 'Previous month', next: 'Next month', month: 'Choose a month',
  pending: 'Update pending. Latest available month: ', missing: 'Month unavailable. Showing the latest data.',
  rank: 'Rankings', region: 'Survey origin', count: 'Count', share: 'Share',
  linear: 'Linear', log: 'Log', more: 'Tap a row for stations', stations: 'MPC codes and representative credits',
  outside: 'In the global total, outside the ranking', empty: 'No ranked discoveries in this period.',
  method: 'Sources and methods', rules: 'Rules', catalog: 'Catalog',
  notes: [
    'Counts use discovery dates from the Minor Planet Center (MPC) Aten, Apollo and Amor catalogs. Atira is included in Aten. Near-Earth comets are excluded.',
    'All-time counts start in August 1898. Year-to-date counts start in January of the selected year. Both end on the last day of the selected month. Catalog revisions can change historical counts.',
    'We credit the country or region leading each survey, falling back to the location of the discovery site. Europe includes the UK and ESA. Russia is separate. International and unassigned discoveries count toward the global total but are not ranked.',
    'Equal counts share a rank. Shares use the global total. The log scale uses log₁₀(1 + count). Linear bar lengths are proportional to counts. These rankings are compiled independently of the MPC.'
  ],
  poster: 'View chart', csv: 'Send CSV', send: 'Share', fail: 'Export failed. Please retry.',
  unsupported: 'Please update WeChat', units: 'NEAs', scale: 'scale', csvDate: 'Through', period: 'Period',
  csvRank: 'Rank', global: 'Global total', latestNote: 'Jump to the latest data'
}
module.exports = { names, zh, en }
