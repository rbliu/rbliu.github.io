'use strict'

const separate = ['国际合作', '待核实']
const keys = ['Aten', 'Apollo', 'Amor']
const monthPattern = /^\d{4}-(0[1-9]|1[0-2])$/
const pad = n => ('0' + n).slice(-2)

function monthEnd(ym) {
  return new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5), 0)).toISOString().slice(0, 10)
}

function lastClosed(now = Date.now()) {
  const beijing = new Date(now + 8 * 3600000)
  return new Date(Date.UTC(beijing.getUTCFullYear(), beijing.getUTCMonth(), 0)).toISOString().slice(0, 7)
}

function move(ym, step) {
  return new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5) - 1 + step, 1)).toISOString().slice(0, 7)
}

function bounds(data, now) {
  const closed = lastClosed(now)
  const through = data.cutoff.slice(0, 7)
  return { first: data.first, latest: through < closed ? through : closed, pending: through < closed }
}

function period(data, ym, yearOnly) {
  if (!monthPattern.test(ym) || ym < data.first || ym > data.cutoff.slice(0, 7)) {
    throw new Error('Month outside the published catalog')
  }
  const from = yearOnly ? ym.slice(0, 4) + '-01' : data.first
  const groups = Object.create(null)
  const families = [0, 0, 0]
  let total = 0
  let added = 0
  for (const key of Object.keys(data.months)) {
    if (key < from || key > ym) continue
    const regions = data.months[key]
    for (const region of Object.keys(regions)) {
      if (!groups[region]) {
        groups[region] = { region, n: 0, types: [0, 0, 0], byCode: Object.create(null) }
      }
      const row = groups[region]
      const stations = regions[region]
      for (const code of Object.keys(stations)) {
        const types = stations[code]
        const count = types[0] + types[1] + types[2]
        row.n += count
        row.byCode[code] = (row.byCode[code] || 0) + count
        for (let i = 0; i < 3; i++) {
          row.types[i] += types[i]
          families[i] += types[i]
        }
        if (key === ym) added += count
        total += count
      }
    }
  }
  const rows = []
  const extras = []
  const sorted = Object.keys(groups).sort((a, b) => groups[b].n - groups[a].n || (a < b ? -1 : 1))
  for (const region of sorted) {
    const row = groups[region]
    if (separate.includes(region)) {
      extras.push(row)
    } else {
      const prev = rows[rows.length - 1]
      row.rank = prev && row.n === prev.n ? prev.rank : rows.length + 1
      rows.push(row)
    }
  }
  return { ym, end: monthEnd(ym), yearOnly, total, added, families, rows, extras }
}

function format(n) {
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

function present(summary, linear, name) {
  const max = summary.rows.length ? summary.rows[0].n : 1
  const logCap = Math.max(1, Math.ceil(Math.log10(1 + max)))
  const fraction = n => linear ? n / max : Math.log10(1 + n) / logCap
  function row(r) {
    const ratio = summary.total ? r.n / summary.total : 0
    return {
      id: r.region, label: name(r.region), rank: r.rank || '', count: format(r.n),
      share: ratio > 0 && ratio < 0.0001 ? '<0.01%' : (ratio * 100).toFixed(2) + '%',
      width: +(100 * fraction(r.n)).toFixed(5),
      color: r.region === '中国' ? '#07877f' : r.rank === 1 ? '#183f5b' : '#5287aa'
    }
  }
  return {
    total: format(summary.total), added: format(summary.added),
    families: keys.map((label, i) => ({ label, count: format(summary.families[i]) })),
    rows: summary.rows.map(row), extras: summary.extras.map(row)
  }
}

function details(data, stats, id) {
  const entry = stats.rows.concat(stats.extras).find(item => item.region === id)
  if (!entry) return null
  const counts = entry.byCode
  const codes = Object.keys(counts).sort((a, b) => counts[b] - counts[a] || (a < b ? -1 : 1))
  return {
    types: keys.map((label, i) => ({ label, count: format(entry.types[i]) })),
    stations: codes.map(code => ({
      code, label: data.stations[id + ':' + code] || code, count: format(counts[code])
    }))
  }
}

module.exports = { pad, keys, monthPattern, monthEnd, lastClosed, move, bounds, period, format, present, details }
