'use strict'

// Build a self-contained, importable project. No network or signing keys required.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const stat = require('./src/stats')
const root = path.resolve(__dirname, '../..')
const dist = path.join(__dirname, 'dist')
const files = [
  'app.js', 'app.json', 'app.wxss', 'sitemap.json', 'stats.js', 'output.js', 'orbits.png', 'labels.js',
  ...['js', 'json', 'wxml'].map(ext => 'pages/ranking/index.' + ext)
]

function validate(data, rules, now = Date.now()) {
  assert.equal(data.schema, 1)
  assert.equal(data.rules, rules.version)
  assert.equal(data.first, '1898-08')
  const through = data.cutoff.slice(0, 7)
  assert(stat.monthPattern.test(through) && data.cutoff === stat.monthEnd(through))
  assert(through <= stat.lastClosed(now), 'Cannot include a partial month')
  const months = Object.keys(data.months).sort()
  assert.equal(months[0], data.first)
  assert.equal(months[months.length - 1], through)
  for (const key of ['Atens.html', 'Apollos.html', 'Amors.html']) {
    assert(data.sources[key] >= data.cutoff, 'MPC catalog predates the cutoff')
  }
  for (const month of months) {
    assert(stat.monthPattern.test(month))
    for (const [origin, stations] of Object.entries(data.months[month])) {
      for (const [code, types] of Object.entries(stations)) {
        assert(data.stations[origin + ':' + code], 'Missing station ' + code)
        assert(types.length === 3 && types.every(n => Number.isSafeInteger(n) && n >= 0))
      }
    }
  }
  const result = stat.period(data, through, false)
  assert(result.total > 0 && result.total === data.total, 'Global count mismatch')
  assert.deepEqual(result.families, stat.keys.map(key => data.families[key]))
  return through
}

function build() {
  const data = JSON.parse(fs.readFileSync(path.join(root, 'nea/data.json'), 'utf8'))
  const rules = JSON.parse(fs.readFileSync(path.join(root, '_nea/rules.json'), 'utf8'))
  const through = validate(data, rules)
  const app = path.join(dist, 'miniprogram')
  const config = {
    description: '近地小行星发现统计 · ' + through,
    projectname: 'nea-monthly',
    appid: 'touristappid',
    compileType: 'miniprogram',
    miniprogramRoot: 'miniprogram/',
    setting: { es6: true, minified: true, urlCheck: true, postcss: true }
  }
  const entries = new Map([
    ['project.config.json', JSON.stringify(config, null, 2) + '\n'],
    ['miniprogram/catalog.js', "'use strict'\nmodule.exports = " + JSON.stringify(data) + '\n']
  ])
  for (const file of files) {
    entries.set('miniprogram/' + file, fs.readFileSync(path.join(__dirname, 'src', file)))
  }
  // Reject unexpected files (including personal developer-tool settings) before packaging.
  if (fs.existsSync(dist)) {
    for (const file of fs.readdirSync(dist, { recursive: true })) {
      const st = fs.lstatSync(path.join(dist, file))
      assert(st.isDirectory() || (st.isFile() && entries.has(file.split(path.sep).join('/'))),
        'Unexpected file in generated dist: ' + file + '. Build in a clean checkout.')
    }
  }
  const size = Array.from(entries.values()).reduce((n, content) => n + Buffer.byteLength(content), 0)
  assert(size < 2 * 1024 * 1024, 'Project exceeds the 2 MiB main package budget')
  for (const [name, content] of entries) {
    const target = path.join(dist, name)
    fs.mkdirSync(path.dirname(target), { recursive: true })
    fs.writeFileSync(target, content)
  }
  console.log('NEA ' + through + ': ' + data.total + ' discoveries, rules v' + data.rules + ', ' + size + ' bytes')
  return { app, data, through }
}

if (require.main === module) build()
module.exports = { build, validate }
