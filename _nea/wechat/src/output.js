'use strict'

function csv(stats, view) {
  const { t, chart } = view
  const lines = [[t.csvDate, t.period, t.csvRank, t.region, t.count, t.share,
    'Aten', 'Apollo', 'Amor', t.global]]
  const display = chart.rows.concat(chart.extras)
  stats.rows.concat(stats.extras).forEach((r, i) => {
    lines.push([stats.end, stats.yearOnly ? t.year : t.all, r.rank || '', display[i].label,
      r.n, display[i].share, ...r.types, stats.total])
  })
  return '\ufeff' + lines.map(row => row.map(v => '"' + String(v).replace(/"/g, '""') + '"').join(',')).join('\r\n')
}

function sendCSV(stats, view) {
  const warn = msg => wx.showToast({ title: msg, icon: 'none' })
  if (!wx.shareFileMessage) return warn(view.t.unsupported)
  const filePath = wx.env.USER_DATA_PATH + '/nea.csv'
  const fileName = 'NEA-' + stats.ym + (stats.yearOnly ? '-YTD' : '-all') + '.csv'
  wx.getFileSystemManager().writeFile({
    filePath, data: csv(stats, view), encoding: 'utf8',
    success() {
      wx.shareFileMessage({
        filePath, fileName,
        fail: e => { if (!/cancel/i.test(e.errMsg)) warn(view.t.fail) }
      })
    },
    fail: () => warn(view.t.fail)
  })
}

// The exported chart uses exactly the same labels, proportions and ranks as the list.
function draw(canvas, view) {
  const { t, chart, end, yearly, linear, rules, source } = view
  const items = chart.rows.concat(chart.extras)
  const height = 368 + items.length * 68 + (chart.extras.length ? 64 : 0)
  const scale = Math.min(1.5, 4096 / height)
  canvas.width = Math.round(1000 * scale)
  canvas.height = Math.round(height * scale)
  const ctx = canvas.getContext('2d')
  ctx.scale(scale, scale)
  const rect = (x, y, w, h, color) => {
    ctx.fillStyle = color
    ctx.fillRect(x, y, w, h)
  }
  function label(s, x, y, size, color = '#163349', align = 'left', bold = false) {
    ctx.font = (bold ? 'bold ' : '') + size + 'px sans-serif'
    ctx.fillStyle = color
    ctx.textAlign = align
    ctx.fillText(String(s), x, y)
  }
  rect(0, 0, 1000, height, '#ffffff')
  rect(0, 0, 1000, 178, '#102c45')
  label(t.title, 38, 58, 38, '#ffffff', 'left', true)
  label(t.through + ' ' + end, 960, 56, 26, '#c4e4ec', 'right')
  label((yearly ? t.year : t.all) + '   ' + chart.total + ' ' + t.unit, 38, 128, 34, '#ffffff')
  label(t.added + '  +' + chart.added, 960, 128, 28, '#98eedc', 'right')
  label(t.region, 38, 228, 24)
  label(linear ? t.linear : 'log₁₀(1 + n)', 356, 228, 23, '#526e80')
  label(t.count, 805, 228, 24, '#526e80', 'right')
  label(t.share, 962, 228, 24, '#526e80', 'right')
  let y = 251
  for (const r of items) {
    if (!r.rank && r === chart.extras[0]) {
      rect(0, y, 1000, 64, '#eff6f7')
      label(t.outside, 38, y + 41, 25, '#466879')
      y += 64
    }
    rect(38, y, 924, 1, '#dbe7ec')
    label(r.rank, 38, y + 43, 24, '#587585')
    label(r.label, 95, y + 44, r.label.length > 15 ? 21 : 27)
    if (r.rank) {
      rect(356, y + 22, 315, 24, '#eef3f6')
      rect(356, y + 22, Math.max(1, 3.15 * r.width), 24, r.color)
    }
    label(r.count, 805, y + 44, 27, '#193d55', 'right', true)
    label(r.share, 962, y + 44, 24, '#526e80', 'right')
    y += 68
  }
  rect(38, y, 924, 1, '#c4d4dc')
  label('Minor Planet Center · ' + source + ' · ' + t.rules + ' v' + rules, 38, y + 46, 21, '#557383')
  label('rbliu.github.io/nea/', 960, y + 46, 21, '#087b79', 'right')
  label(chart.families.map(v => v.label + '  ' + v.count).join('      '), 38, y + 84, 22)
}

function preview(page) {
  if (page.data.busy) return
  const view = page.data
  page.setData({ busy: true })
  const failed = () => {
    page.setData({ busy: false })
    wx.showToast({ title: view.t.fail, icon: 'none' })
  }
  wx.createSelectorQuery().select('#poster').node().exec(res => {
    try {
      const canvas = res[0].node
      draw(canvas, view)
      wx.canvasToTempFilePath({
        canvas, fileType: 'png', destWidth: canvas.width, destHeight: canvas.height,
        success: ({ tempFilePath }) => {
          page.setData({ busy: false })
          wx.previewImage({ urls: [tempFilePath], fail: failed })
        },
        fail: failed
      })
    } catch (e) { failed() }
  })
}

module.exports = { csv, sendCSV, draw, preview }
