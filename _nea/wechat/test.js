'use strict'

const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs')
const compiler = require('miniprogram-compiler')
const { build, validate } = require('./build')
const { options } = require('./upload')
const { app, data, through } = build()
const stat = require('./dist/miniprogram/stats')
const output = require('./dist/miniprogram/output')
assert.deepEqual(require('./dist/miniprogram/catalog'), data)
assert.equal(stat.monthEnd('2024-02'), '2024-02-29')
assert.equal(stat.lastClosed(Date.parse('2026-12-31T15:59:59Z')), '2026-11')
assert.equal(stat.lastClosed(Date.parse('2026-12-31T16:00:00Z')), '2026-12')
assert.equal(stat.move('1900-01', -1), '1899-12')
assert.throws(() => validate({ ...data, total: data.total + 1 }, { version: data.rules }), /mismatch/)
assert.throws(() => stat.period(data, '2026-13', false))
assert.throws(() => stat.period(data, stat.move(through, 1), false))
assert(stat.bounds(data, Date.parse('2099-02-01')).pending)
const fixture = { first: '2025-12', cutoff: '2026-03-31', stations: {}, months: {
  '2025-12': { '中国': { '001': [100, 0, 0] } },
  '2026-02': {
    '美国': { '002': [0, 1, 1] }, '欧洲': { '003': [0, 0, 2] }, '中国': { '001': [1, 0, 0] },
    '国际合作': { J43: [2, 1, 1] }, '待核实': { '247': [1, 0, 0] }
  }
} }
const sample = stat.period(fixture, '2026-03', true)
assert.deepEqual(sample.rows.map(r => r.rank), [1, 1, 3])
assert.equal(sample.added, 0)
assert.equal(sample.total, 10)
assert.equal(stat.present(sample, true, k => k).rows[2].share, '10.00%')
assert.equal(stat.period(fixture, '2026-01', true).total, 0)
assert.equal(stat.period(fixture, '2026-02', false).total, 110)

// Independent incremental reference for every calendar month and both intervals.
function collect(acc, regions) {
  for (const [name, sites] of Object.entries(regions || {})) {
    const entry = acc[name] || (acc[name] = { sum: 0, types: [0, 0, 0], stations: {} })
    for (const [code, values] of Object.entries(sites)) {
      const n = values.reduce((a, b) => a + b)
      entry.sum += n
      entry.stations[code] = (entry.stations[code] || 0) + n
      values.forEach((x, i) => { entry.types[i] += x })
    }
  }
}

const all = {}
let year = {}
let months = 0
for (let ym = data.first; ym <= through; ym = stat.move(ym, 1)) {
  if (ym.endsWith('-01')) year = {}
  const delta = {}
  for (const group of [all, year, delta]) collect(group, data.months[ym])
  for (const ref of [all, year]) {
    const state = stat.period(data, ym, ref === year)
    const sum = obj => Object.values(obj).reduce((n, v) => n + v.sum, 0)
    assert.equal(state.total, sum(ref))
    assert.equal(state.added, sum(delta))
    assert.equal(state.rows.length + state.extras.length, Object.keys(ref).length)
    for (const row of state.rows.concat(state.extras)) {
      const expect = ref[row.region]
      assert.equal(row.n, expect.sum)
      assert.deepEqual(row.types, expect.types)
      assert.deepEqual({ ...row.byCode }, expect.stations)
      if (['国际合作', '待核实'].includes(row.region)) assert(!row.rank)
      else assert.equal(row.rank, state.rows.filter(r => r.n > row.n).length + 1)
    }
  }
  months++
}
console.log('Verified counts, ranks, classes and stations in ' + months * 2 + ' month/period combinations')

// Use the WeChat compiler to render the actual template and exercise its page handlers.
const css = compiler.wxssToJs(app)
assert(css.includes('family-count') && css.includes('station-caption'))
const render = new Function('global', 'window', compiler.wxmlToJs(app))({}, {})('pages/ranking/index.wxml')
let page, notice = ''
global.Page = definition => { page = definition }
global.wx = { setNavigationBarTitle() {}, showToast(e) { notice = e.title } }
require('./dist/miniprogram/pages/ranking/index')
page.setData = update => Object.assign(page.data, update)
const e = (key, value) => ({ currentTarget: { dataset: { [key]: value } } })
const markup = () => JSON.stringify(render(page.data))
page.onLoad()
assert.equal(page.data.ym, through)
assert.equal(page.stats.total, data.total)
assert(markup().includes(stat.format(data.total)))
assert.equal(markup().split('"bindtap":"expand"').length - 1, Object.keys(all).length)
page.expand(e('region', '中国'))
assert(markup().includes('O18') && markup().includes('WFST'))
page.expand(e('region', '中国'))
assert(!page.data.detail)
page.next()
assert.equal(page.data.ym, through)
page.pickYear({ detail: { value: page.data.years.length - 1 } })
page.pickMonth({ detail: { value: 0 } })
page.previous()
assert.equal(page.data.ym, data.first)
assert.equal(page.stats.total, 1)
page.changeMode(e('mode', 'year'))
page.changeScale(e('scale', 'linear'))
page.language()
page.toggleNotes()
assert(markup().includes('Sources and methods'))
assert.equal(page.data.chart.rows[0].width, 100)
const shared = page.onShareAppMessage()
const query = Object.fromEntries(new URLSearchParams(shared.path.split('?')[1]))
assert.deepEqual(query, { month: data.first, mode: 'year', lang: 'en', scale: 'linear' })
page.onLoad(query)
assert.equal(page.onShareTimeline().title, shared.title)
page.onLoad({ month: '2099-02' })
assert(notice && page.data.ym === through)
const csv = output.csv(page.stats, page.data)
assert.equal(csv.split('\r\n').length, Object.keys(all).length + 1)
assert(csv.includes('国际合作') && csv.includes(String(data.total)))
let drawn = []
const canvas = { getContext() { return { scale() {}, fillRect() {}, fillText(s) { drawn.push(s) } } } }
output.draw(canvas, page.data)
assert(drawn.includes('中国') && drawn.some(s => s.includes(data.cutoff)))
assert(fs.existsSync(path.join(app, 'orbits.png')))

const env = { GITHUB_REF: 'refs/heads/master', GITHUB_RUN_NUMBER: '3' }
const now = Date.parse('2026-12-20')
assert.throws(() => options('2026-11', env, now), /APPID/)
assert.throws(() => options('2026-10', env, now), /complete month/)
assert.throws(() => options('2026-11', { ...env, GITHUB_REF: 'refs/heads/dev' }, now), /master/)
assert.throws(() => options('2026-11', { ...env, WECHAT_APPID: 'wx1234567890abcdef' }, now), /UPLOAD_KEY/)
console.log('WXML, WXSS, navigation, station details, exports, shared filters and upload guards passed')
