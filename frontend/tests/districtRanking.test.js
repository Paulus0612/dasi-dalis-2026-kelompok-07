import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeDistrictRanking, getDistrictInsight } from '../src/utils/districtRanking.js'
import { getStatusCountScale } from '../src/utils/statusDistribution.js'

const row = (county, district, diarrheaStatus = 'Diare') => ({ county, district, diarrheaStatus })
const repeat = (r, count) => Array.from({ length: count }, () => ({ ...r }))
test('counts only Diare and separates same district names in different counties', () => {
  const records = [...repeat(row('A', 'X'), 6), ...repeat(row('B', 'X'), 7), row('A', 'X', 'Tidak Diare'), row('A', 'X', '')]
  const result = summarizeDistrictRanking(records)
  assert.equal(result.diarrhea, 13)
  assert.deepEqual(result.rows.map((r) => [r.county, r.district, r.count]), [['B', 'X', 7], ['A', 'X', 6]])
})
test('separates incomplete locations and never guesses the county', () => {
  const result = summarizeDistrictRanking([row('', 'X'), row('B', ' '), row('', ''), row('A', 'X', 'Tidak Diare')])
  assert.equal(result.unknown, 3)
  assert.equal(result.rows.length, 0)
})
test('suppresses small cells before producing display rows', () => {
  const result = summarizeDistrictRanking([...repeat(row('A', 'X'), 4), ...repeat(row('A', 'Y'), 5)])
  assert.equal(result.suppressed, 1)
  assert.deepEqual(result.rows.map((r) => r.district), ['Y'])
  assert.doesNotMatch(getDistrictInsight(result), /\bX\b/)
})
test('supports all eligible districts and stable tie handling', () => {
  const result = summarizeDistrictRanking(Array.from({ length: 12 }, (_, i) => repeat(row('A', `K${i}`), 5)).flat())
  assert.equal(result.rows.length, 12)
  assert.match(getDistrictInsight(result), /12 pasangan wilayah/)
  assert.ok(getStatusCountScale(result.rows).max >= 5)
})
test('handles no records and no positive labels', () => {
  assert.equal(summarizeDistrictRanking([]).diarrhea, 0)
  assert.equal(summarizeDistrictRanking([row('A', 'X', 'Tidak Diare')]).rows.length, 0)
})
