import test from 'node:test'
import assert from 'node:assert/strict'
import { quantile, summarizeAnthropometry, getNumericScale, getAnthropometryInsight } from '../src/utils/anthropometry.js'
import { scopeAnalyticsRecords, DEFAULT_ANALYTICS_FILTERS } from '../src/utils/analyticsFilters.js'

const data = (values, extra = {}) => values.map((weightKg) => ({ ageMonths: '12', sex: 'L', weightKg, heightCm: '75', county: 'A', ...extra }))
test('linear quantiles include even and odd sample sizes', () => {
  assert.equal(quantile([1, 2, 3, 4], .25), 1.75)
  assert.equal(quantile([1, 2, 3, 4], .5), 2.5)
  assert.equal(quantile([1, 2, 3, 4, 5], .75), 4)
  assert.equal(quantile([], .5), null)
})
test('uses exact age and sex, accepts valid records of either diarrhea status', () => {
  const records = [...data([5, 6, 7, 8, 9]), ...data([6, 7, 8, 9, 10], { sex: 'Perempuan', diarrheaStatus: 'Tidak Diare' }), ...data([9, 10, 11, 12, 13], { ageMonths: '13' })]
  const result = summarizeAnthropometry(records, 'weightKg')
  assert.deepEqual(result.rows.map((r) => [r.age, r.sex, r.median, r.n]), [[12, 'L', 7, 5], [12, 'P', 8, 5], [13, 'L', 11, 5]])
  assert.equal(result.displayed, 15)
})
test('height uses height values rather than weight', () => {
  const result = summarizeAnthropometry(data([1, 2, 3, 4, 5]), 'heightCm')
  assert.equal(result.rows[0].median, 75)
})
test('flags IQR extremes separately without removing them', () => {
  const records = data([1, 2, 3, 4, 100])
  const before = structuredClone(records)
  const result = summarizeAnthropometry(records, 'weightKg')
  assert.equal(result.rows[0].n, 5)
  assert.equal(result.rows[0].median, 3)
  assert.equal(result.flagged, 1)
  assert.equal(result.displayed, 5)
  assert.deepEqual(records, before)
})
test('missing and invalid measurements and profiles remain separate', () => {
  const records = [...data(['', null, 0, -1, 'x', Infinity]), ...data([8], { ageMonths: '61' }), ...data([8], { sex: '?' }), ...data([5, 6, 7, 8, 9])]
  const s = summarizeAnthropometry(records, 'weightKg')
  assert.equal(s.missing, 2)
  assert.equal(s.invalid, 4)
  assert.equal(s.unknownProfile, 2)
  assert.equal(s.displayed + s.missing + s.invalid + s.unknownProfile + s.suppressedRecords, records.length)
})
test('age 60 remains a distinct group and small groups are suppressed', () => {
  const result = summarizeAnthropometry([...data([5, 6, 7, 8, 9], { ageMonths: '60' }), ...data([5, 6, 7, 8], { ageMonths: '59' })], 'weightKg')
  assert.deepEqual(result.rows.map((r) => r.age), [60])
  assert.equal(result.suppressed, 1)
  assert.equal(result.suppressedRecords, 4)
})
test('consumes filtered records, not the original unfiltered data', () => {
  const records = [...data([5, 6, 7, 8, 9]), ...data([15, 16, 17, 18, 19], { county: 'B' })]
  const result = summarizeAnthropometry(scopeAnalyticsRecords(records, { ...DEFAULT_ANALYTICS_FILTERS, county: 'B' }), 'weightKg')
  assert.equal(result.rows[0].median, 17)
  assert.equal(result.displayed, 5)
})
test('empty and suppressed-only results have no point rows', () => {
  assert.deepEqual(summarizeAnthropometry([], 'weightKg').rows, [])
  assert.deepEqual(summarizeAnthropometry(data([1]), 'weightKg').rows, [])
  assert.throws(() => summarizeAnthropometry([], 'invalid'))
})
test('scale contains quartiles and has finite zero-based ticks', () => {
  for (const maximum of [1, 2.2, 9.75, 94, 155]) {
    const scale = getNumericScale(maximum)
    assert.equal(scale.ticks[0], 0)
    assert.ok(scale.max >= maximum)
    assert.ok(scale.ticks.every(Number.isFinite))
  }
})
test('insight describes displayed groups rather than clinical conclusions', () => {
  assert.match(getAnthropometryInsight([{ age: 12, sex: 'P', q1: 3, q3: 5 }, { age: 13, sex: 'L', q1: 2, q3: 6 }], 'Berat badan'), /13 bulan/)
  assert.match(getAnthropometryInsight([], 'Berat badan'), /Belum tersedia/)
})
