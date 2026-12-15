import test from 'node:test'
import assert from 'node:assert/strict'
import {
  summarizeStatusDistribution,
  getStatusCountScale,
  getStatusDistributionInsight,
  formatStatusPercent,
} from '../src/utils/statusDistribution.js'
import { DEFAULT_ANALYTICS_FILTERS, scopeAnalyticsRecords } from '../src/utils/analyticsFilters.js'

const summarize = (...statuses) => summarizeStatusDistribution(statuses.map((diarrheaStatus) => ({ diarrheaStatus })))

test('Menghitung distribusi dari seluruh catatan, bukan jumlah ID unik', () => {
  const summary = summarizeStatusDistribution([
    { id: 'A', diarrheaStatus: 'Diare' },
    { id: 'A', diarrheaStatus: 'Diare' },
    { id: 'B', diarrheaStatus: 'Tidak Diare' },
  ])
  assert.equal(summary.valid, 3)
  assert.deepEqual(summary.categories.map((c) => c.count), [2, 1])
  assert.equal(summary.categories[0].percent, 200 / 3)
})

test('Rekonsiliasi angka audit menggunakan fixture sintetis', () => {
  const result = summarize(...Array(873).fill('Diare'), ...Array(157).fill('Tidak Diare'))
  assert.equal(result.total, 1030)
  assert.equal(result.valid, 1030)
  assert.deepEqual(result.categories.map((c) => formatStatusPercent(c.percent)), ['84,8%', '15,2%'])
})

test('Normalisasi mengikuti fungsi yang sudah digunakan App', () => {
  const result = summarize(' DIARE ', 'tidak diare', 'Tidak Diare')
  assert.deepEqual(result.categories.map((c) => c.count), [1, 2])
})

test('Status kosong dan invalid dipisahkan dari penyebut', () => {
  const result = summarize('Diare', 'Tidak Diare', '', null, undefined, '  ', 'Unknown', '0')
  assert.equal(result.total, 8)
  assert.equal(result.valid, 2)
  assert.equal(result.missing, 4)
  assert.equal(result.invalid, 2)
  assert.deepEqual(result.categories.map((c) => c.percent), [50, 50])
  assert.equal(result.valid + result.missing + result.invalid, result.total)
})

test('Data kosong dan seluruh label tidak valid menghasilkan N/A', () => {
  for (const result of [summarize(), summarize('', 'invalid')]) {
    assert.equal(result.valid, 0)
    assert.deepEqual(result.categories.map((c) => c.percent), [null, null])
    assert.equal(formatStatusPercent(result.categories[0].percent), 'N/A')
    assert.match(getStatusDistributionInsight(result), /Belum ada/)
  }
})

test('Kategori tanpa catatan memiliki nol yang sebenarnya', () => {
  for (const status of ['Diare', 'Tidak Diare']) {
    const result = summarize(status, status)
    assert.deepEqual(result.categories.map((c) => c.percent), status === 'Diare' ? [100, 0] : [0, 100])
    assert.match(getStatusDistributionInsight(result), /satu kategori tidak memiliki catatan/)
  }
})

test('Storytelling mengikuti kategori yang lebih banyak atau sama', () => {
  assert.match(getStatusDistributionInsight(summarize('Diare', 'Diare', 'Tidak Diare')), /Diare lebih banyak/)
  assert.match(getStatusDistributionInsight(summarize('Tidak Diare', 'Tidak Diare', 'Diare')), /Tidak Diare lebih banyak/)
  assert.match(getStatusDistributionInsight(summarize('Diare', 'Tidak Diare')), /jumlah catatan yang sama/)
})

test('Perubahan filter wilayah mengubah agregat dan narasi', () => {
  const records = [
    { county: 'A', diarrheaStatus: 'Diare' },
    { county: 'A', diarrheaStatus: 'Diare' },
    { county: 'A', diarrheaStatus: 'Tidak Diare' },
    { county: 'B', diarrheaStatus: 'Tidak Diare' },
    { county: 'B', diarrheaStatus: 'Tidak Diare' },
    { county: 'B', diarrheaStatus: 'Diare' },
  ]
  for (const county of ['A', 'B']) {
    const result = summarizeStatusDistribution(scopeAnalyticsRecords(records, { ...DEFAULT_ANALYTICS_FILTERS, county }))
    assert.equal(result.valid, 3)
    assert.deepEqual(result.categories.map((c) => c.count), county === 'A' ? [2, 1] : [1, 2])
  }
})

test('Skala batang adalah jumlah dengan titik nol dan interval utuh', () => {
  for (const count of [0, 1, 2, 3, 6, 12, 97, 873, 1030, 100000]) {
    const scale = getStatusCountScale([{ count }, { count: 0 }])
    assert.equal(scale.ticks[0], 0)
    assert.equal(scale.ticks.at(-1), scale.max)
    assert.ok(scale.max >= count && scale.max > 0)
    assert.ok(scale.ticks.every(Number.isInteger))
    assert.ok(scale.ticks.length <= 5)
  }
})
