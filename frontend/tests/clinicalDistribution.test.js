import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeStoolFrequency, stoolFrequencyCategory, summarizeStoolShape, clinicalCoverage, stoolFrequencyInsight, stoolShapeInsight } from '../src/utils/clinicalDistribution.js'

const many = (n, stoolFrequency, diarrheaStatus, stoolShape = 'Cair') => Array.from({ length: n }, () => Object.freeze({ stoolFrequency, diarrheaStatus, stoolShape }))

test('BAB frequency percentages use separate valid totals within each status', () => {
  const summary = summarizeStoolFrequency([...many(20, 2, 'Diare'), ...many(10, 5, 'Diare'), ...many(5, 2, 'Tidak Diare'), ...many(15, 5, 'Tidak Diare')])
  assert.deepEqual([summary.diarrheaTotal, summary.nonDiarrheaTotal, summary.valid], [30, 20, 50])
  assert.deepEqual(summary.rows.map(r => [r.frequency, r.diarrhea, r.nonDiarrhea]), [[2, 20, 5], [5, 10, 15]])
  assert.equal(summary.rows[0].diarrheaPercent, 20 / 30 * 100)
  assert.equal(summary.rows[0].nonDiarrheaPercent, 25)
  assert.match(stoolFrequencyInsight(summary), /2 nilai frekuensi/)
})
test('BAB category handles technically valid integers and does not invent bins', () => {
  assert.equal(stoolFrequencyCategory('0'), '0')
  assert.equal(stoolFrequencyCategory(' 4.0 '), '4')
  for (const invalid of ['', '2.5', '-1', 'Infinity', 'NaN', '2x']) assert.equal(stoolFrequencyCategory(invalid), null)
  const summary = summarizeStoolFrequency([...many(5, 12, 'Diare'), ...many(5, 0, 'Tidak Diare')])
  assert.deepEqual(summary.rows.map(r => r.frequency), [0, 12])
  assert.match(stoolFrequencyInsight(summary), /Tidak ditemukan/)
})
test('Missing and invalid frequency or status excluded once; absent status proportion is N/A', () => {
  const summary = summarizeStoolFrequency([...many(5, 3, 'Diare'), ...many(1, '', ''), ...many(1, -1, 'Diare'), ...many(1, 3, ''), ...many(1, 3, 'lain')])
  assert.deepEqual([summary.total, summary.valid, summary.missingFactor, summary.invalidFactor, summary.missingStatus, summary.invalidStatus], [9, 5, 1, 1, 1, 1])
  assert.equal(summary.rows[0].diarrheaPercent, 100)
  assert.equal(summary.rows[0].nonDiarrheaPercent, null)
  assert.match(clinicalCoverage(summary), /4 catatan kosong atau tidak valid/)
})
test('Small BAB frequencies preserve their label without counts; denominator includes all valid data', () => {
  const summary = summarizeStoolFrequency([...many(10, 2, 'Diare'), ...many(5, 2, 'Tidak Diare'), ...many(1, 8, 'Diare')])
  assert.deepEqual(summary.rows[1], { frequency: 8, state: 'suppressed' })
  assert.equal(summary.suppressed, 1)
  assert.equal(summary.rows[0].diarrheaPercent, 10 / 11 * 100)
  assert.equal(summary.displayed, 15)
})
test('Stool shape uses valid statuses within each original recorded shape', () => {
  const summary = summarizeStoolShape([...many(15, 3, 'Diare', 'Cair'), ...many(5, 3, 'Tidak Diare', 'Cair'), ...many(5, 3, 'Diare', 'Padat'), ...many(15, 3, 'Tidak Diare', 'Padat'), ...many(1, 3, 'Diare', ''), ...many(1, 3, '', 'Padat')])
  assert.deepEqual(summary.rows.map(r => [r.label, r.n, r.diarrheaPercent]), [['Cair', 20, 75], ['Padat', 20, 25]])
  assert.equal(summary.valid, 40)
  assert.equal(summary.missingFactor, 1)
  assert.equal(summary.missingStatus, 1)
  assert.match(stoolShapeInsight(summary), /Cair.*75,0%/)
})
test('Stool shape keeps rare groups hidden; handles ties and empty input', () => {
  const summary = summarizeStoolShape([...many(5, 3, 'Diare', 'A'), ...many(5, 3, 'Tidak Diare', 'A'), ...many(5, 3, 'Diare', 'B'), ...many(5, 3, 'Tidak Diare', 'B'), ...many(2, 3, 'Diare', 'C')])
  assert.equal(summary.suppressed, 1)
  assert.match(stoolShapeInsight(summary), /sama/)
  assert.deepEqual(summarizeStoolFrequency([]).rows, [])
  assert.deepEqual(summarizeStoolShape([]).rows, [])
  assert.match(stoolShapeInsight(summarizeStoolShape([])), /Belum/)
})
