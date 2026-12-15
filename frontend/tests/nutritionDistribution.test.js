import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeBoxPlot, boxPlotInsight, summarizeFoodHeatmap, foodHeatmapInsight, summarizeFoodStatus, foodStatusInsight, foodCategory } from '../src/utils/nutritionDistribution.js'

const rec = (extra = {}) => ({ ageMonths: '12', weightKg: '10', heightCm: '75', diarrheaStatus: 'Diare', foodType: 'ASI', ...extra })
const many = (count, extra) => Array.from({ length: count }, () => rec(extra))

test('Tukey whiskers use actual values and preserve outlier count in n', () => {
  const values = [1, 2, 3, 4, 5, 100]
  const result = summarizeBoxPlot(values.map((v) => rec({ weightKg: String(v) })), 'weightKg')
  const row = result.rows[0]
  assert.equal(row.n, 6); assert.equal(row.median, 3.5); assert.equal(row.q1, 2.25); assert.equal(row.q3, 4.75)
  assert.equal(row.low, 1); assert.equal(row.high, 5); assert.equal(row.flagged, 1)
})
test('BB and TB are independent and use common age groups', () => {
  const records = [...many(5, { ageMonths: '60', weightKg: '11', heightCm: '80' }), ...many(5, { ageMonths: '60', diarrheaStatus: 'Tidak Diare', weightKg: '9', heightCm: '70' })]
  const bb = summarizeBoxPlot(records, 'weightKg'), tb = summarizeBoxPlot(records, 'heightCm')
  assert.equal(bb.rows.length, 2); assert.match(bb.rows[0].age, /^60 bulan/)
  assert.equal(bb.rows[0].median, 11); assert.equal(tb.rows[0].median, 80)
  assert.match(boxPlotInsight(bb.rows, 'kg'), /2 kg/)
})
test('Box plot accounts for missing, invalid, age, status and suppression', () => {
  const result = summarizeBoxPlot([rec({ weightKg: '' }), rec({ weightKg: '0' }), rec({ weightKg: 'abc' }), rec({ ageMonths: '' }), rec({ diarrheaStatus: '' }), ...many(4)], 'weightKg')
  assert.deepEqual([result.missing, result.invalid, result.unknownAge, result.unknownStatus, result.suppressed, result.displayed], [1, 2, 1, 1, 1, 0])
  assert.equal(result.rows.length, 0)
})
test('Box plot supports empty and equal median conditions', () => {
  assert.equal(summarizeBoxPlot([], 'heightCm').rows.length, 0)
  const rows = summarizeBoxPlot([...many(5), ...many(5, { diarrheaStatus: 'Tidak Diare' })], 'weightKg').rows
  assert.match(boxPlotInsight(rows, 'kg'), /sama/)
  assert.throws(() => summarizeBoxPlot([], 'invalid'))
})
test('Heatmap percentages use valid food within each age group, regardless of diarrhea status', () => {
  const r = summarizeFoodHeatmap([...many(15), ...many(5, { foodType: 'Bubur', diarrheaStatus: '' }), ...many(5, { ageMonths: '6', foodType: 'Bubur' }), rec({ foodType: '' }), rec({ ageMonths: 'x' })])
  assert.equal(r.valid, 25); assert.equal(r.missingFood, 1); assert.equal(r.unknownAge, 1)
  const row = r.rows.find((x) => x.age === '12–23 bulan')
  assert.equal(row.n, 20); assert.equal(row.cells.find((x) => x.food === 'ASI').percent, 75)
  assert.equal(r.rows[0].cells.find((x) => x.food === 'ASI').percent, 0)
  assert.match(foodHeatmapInsight(r), /Bubur/)
})
test('Heatmap hides small cells and one complementary cell, but preserves other proportions', () => {
  const r = summarizeFoodHeatmap([...many(1), ...many(8, { foodType: 'Bubur' }), ...many(9, { foodType: 'Nasi' })])
  assert.equal(r.suppressed, 2)
  const row = r.rows[0]
  assert.equal(row.cells.filter((x) => x.hidden).length, 2)
  assert.equal(row.cells.find((x) => x.food === 'ASI').count, null)
  assert.equal(row.cells.find((x) => x.food === 'Nasi').percent, 50)
})
test('Heatmap small rows do not expose count or denominator', () => {
  const r = summarizeFoodHeatmap(many(4))
  assert.equal(r.rows[0].n, null); assert.equal(r.rows[0].cells[0].percent, null)
  assert.match(foodHeatmapInsight(r), /Belum/)
})
test('Food status uses both valid statuses per category and reports missing independently', () => {
  const r = summarizeFoodStatus([...many(15), ...many(5, { diarrheaStatus: 'Tidak Diare' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'unknown' }), rec({ foodType: '' })])
  assert.equal(r.valid, 20); assert.equal(r.displayed, 20); assert.equal(r.missingStatus, 1); assert.equal(r.invalidStatus, 1); assert.equal(r.missingFood, 1)
  assert.equal(r.rows[0].diarrheaPercent, 75); assert.equal(r.rows[0].nonDiarrheaPercent, 25)
  assert.equal(r.rows[0].n, 20)
})
test('Food category mode normalizes only case, Unicode and spaces', () => {
  assert.equal(foodCategory(' ASI  +  MPASI '), 'ASI  +  MPASI')
  assert.equal(foodCategory(' ASI  +  MPASI ', 'normalized'), 'asi + mpasi')
  assert.notEqual(foodCategory('ASI', 'normalized'), foodCategory('ASI + MPASI', 'normalized'))
  const records = [...many(5, { foodType: 'ASI' }), ...many(5, { foodType: 'asi' })]
  assert.equal(summarizeFoodStatus(records).rows.length, 2)
  assert.equal(summarizeFoodStatus(records, 'normalized').rows.length, 1)
})
test('Food status hides small positive cells but distinguishes zero and no data', () => {
  const r = summarizeFoodStatus([...many(9), rec({ diarrheaStatus: 'Tidak Diare' }), ...many(5, { foodType: 'Bubur' })])
  assert.equal(r.suppressed, 1); assert.equal(r.rows.length, 1); assert.equal(r.rows[0].nonDiarrheaPercent, 0)
  assert.match(foodStatusInsight(r.rows), /Bubur/)
  assert.equal(summarizeFoodStatus([]).rows.length, 0)
})
