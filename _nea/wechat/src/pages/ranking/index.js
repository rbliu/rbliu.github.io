'use strict'

const data = require('../../catalog')
const stat = require('../../stats')
const labels = require('../../labels')
const output = require('../../output')

function caption(ym, en) {
  return en ? ym : ym.slice(0, 4) + ' 年 ' + Number(ym.slice(5)) + ' 月'
}

Page({
  data: { ready: false, expanded: '', detail: null, showNotes: false, busy: false },

  onLoad(query = {}) {
    this.en = query.lang === 'en'
    this.yearly = query.mode === 'year'
    this.linear = query.scale === 'linear'
    const limits = stat.bounds(data)
    const valid = stat.monthPattern.test(query.month) && query.month >= limits.first && query.month <= limits.latest
    this.render(valid ? query.month : limits.latest)
    if (query.month && !valid) {
      wx.showToast({ title: this.data.t.missing, icon: 'none', duration: 3000 })
    }
  },

  onShow() {
    if (this.data.ready && stat.lastClosed() !== this.closed) this.render(this.data.ym)
  },

  render(ym) {
    const en = this.en
    const t = en ? labels.en : labels.zh
    const { first, latest, pending } = stat.bounds(data)
    this.closed = stat.lastClosed()
    if (ym < first || ym > latest) return
    if (!this.stats || ym !== this.stats.ym || this.stats.yearOnly !== this.yearly) {
      this.stats = stat.period(data, ym, this.yearly)
    }
    const chart = stat.present(this.stats, this.linear, key => en ? labels.names[key] || key : key)
    const years = []
    const options = this.monthsFor(ym, first, latest)
    const months = options.map(m => en ? m : Number(m) + ' 月')
    for (let y = +latest.slice(0, 4); y >= +first.slice(0, 4); y--) years.push(y + (en ? '' : ' 年'))
    if (!this.data.ready || this.data.en !== en) wx.setNavigationBarTitle({ title: t.title })
    this.setData({
      ready: true, ym, first, latest, pending, years, months,
      yearIndex: Number(latest.slice(0, 4)) - Number(ym.slice(0, 4)), monthIndex: options.indexOf(ym.slice(5)),
      en, t, chart, yearly: this.yearly, linear: this.linear,
      end: this.stats.end, rules: data.rules, source: data.sources['Atens.html'],
      expanded: '', detail: null
    })
  },

  // Separate pickers allow dates before 1970 and clamp the two partial boundary years.
  pickYear(e) {
    const y = Number(this.data.latest.slice(0, 4)) - Number(e.detail.value)
    const target = y + this.data.ym.slice(4)
    this.render(target < this.data.first ? this.data.first : target > this.data.latest ? this.data.latest : target)
  },
  pickMonth(e) {
    const { ym, first, latest } = this.data
    const target = ym.slice(0, 5) + this.monthsFor(ym, first, latest)[Number(e.detail.value)]
    if (target >= first && target <= latest) this.render(target)
  },
  monthsFor(ym, first, latest) {
    const mm = []
    for (let i = 1; i <= 12; i++) {
      const key = ym.slice(0, 5) + stat.pad(i)
      if (key >= first && key <= latest) mm.push(stat.pad(i))
    }
    return mm
  },
  previous() { this.render(stat.move(this.data.ym, -1)) },
  next() { this.render(stat.move(this.data.ym, 1)) },
  latest() { this.render(this.data.latest) },
  changeMode(e) {
    this.yearly = e.currentTarget.dataset.mode === 'year'
    this.render(this.data.ym)
  },
  changeScale(e) {
    this.linear = e.currentTarget.dataset.scale === 'linear'
    this.render(this.data.ym)
  },
  language() { this.en = !this.en; this.render(this.data.ym) },
  expand(e) {
    const id = e.currentTarget.dataset.region
    const detail = this.data.expanded === id ? null : stat.details(data, this.stats, id)
    this.setData({ expanded: detail ? id : '', detail })
  },
  toggleNotes() { this.setData({ showNotes: !this.data.showNotes }) },
  shareInfo() {
    const { ym, t, chart, yearly, en, linear } = this.data
    return {
      title: t.title + ' · ' + caption(ym, en) + ' · ' + (yearly ? t.year : t.all) + ' ' + chart.total + ' ' + t.unit,
      query: 'month=' + ym + '&mode=' + (yearly ? 'year' : 'all') +
             '&lang=' + (en ? 'en' : 'zh') + '&scale=' + (linear ? 'linear' : 'log')
    }
  },
  onShareAppMessage() {
    const { title, query } = this.shareInfo()
    return { title, path: '/pages/ranking/index?' + query }
  },
  onShareTimeline() { return this.shareInfo() },
  sendCSV() { output.sendCSV(this.stats, this.data) },
  poster() { output.preview(this) }
})
