import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeStoolMatrix, stoolMatrixInsight, summarizeTemperature, temperatureValue, temperatureCoverage, temperatureInsight } from '../src/utils/clinicalAdvanced.js'

const rec = (extra = {}) => ({ stoolShape: 'Cair', stoolFrequency: '4', temperature: '37.5', diarrheaStatus: 'Diare', ...extra })
const many = (n, extra) => Array.from({ length: n }, () => rec(extra))
const two = (d, t, extra) => [...many(d, extra), ...many(t, { ...extra, diarrheaStatus: 'Tidak Diare' })]

test('Stool matrix preserves discrete numeric frequencies and original categories, counts not proportions', () => {
  const s = summarizeStoolMatrix([...two(10, 5), ...two(5, 5, { stoolFrequency: '2.0', stoolShape: 'Padat' })])
  assert.deepEqual(s.frequencies, [2, 4])
  assert.deepEqual(s.shapes, ['Cair', 'Padat'])
  assert.deepEqual(s.cells.map(c => [c.shape, c.frequency, c.state, c.n, c.diarrhea, c.nonDiarrhea]), [['Cair', 2, 'empty', 0, 0, 0], ['Cair', 4, 'ready', 15, 10, 5], ['Padat', 2, 'ready', 10, 5, 5], ['Padat', 4, 'empty', 0, 0, 0]])
  assert.equal(s.valid, 25)
  assert.match(stoolMatrixInsight(s), /Cair.*4 kali.*15 observasi/)
})
test('Stool matrix distinguishes zero combinations from suppressed cells and omits hidden counts', () => {
  const s = summarizeStoolMatrix([...two(10, 2), ...two(5, 5, { stoolFrequency: '2', stoolShape: 'Padat' })])
  assert.equal(s.cells.find(c => c.shape === 'Cair' && c.frequency === 4).n, undefined)
  assert.equal(s.cells.find(c => c.shape === 'Cair' && c.frequency === 4).state, 'suppressed')
  assert.equal(s.cells.find(c => c.shape === 'Cair' && c.frequency === 2).state, 'empty')
  assert.equal(s.displayed, 10)
  assert.match(stoolMatrixInsight(s), /Padat/)
})
test('Stool matrix accounts for excluded observations once and handles empty input', () => {
  const s = summarizeStoolMatrix([...many(5), rec({ stoolShape: '', stoolFrequency: '' }), rec({ stoolFrequency: '-1' }), rec({ stoolFrequency: '2.5' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'other' })])
  assert.deepEqual([s.valid, s.missingFactor, s.invalidFactor, s.missingStatus, s.invalidStatus], [5, 1, 2, 1, 1])
  assert.equal(s.valid + s.missingFactor + s.invalidFactor + s.missingStatus + s.invalidStatus, s.total)
  assert.deepEqual(summarizeStoolMatrix([]).cells, [])
})
test('Stool matrix tie insight does not select a false unique winner', () => {
  const s = summarizeStoolMatrix([...two(5, 5), ...two(5, 5, { stoolFrequency: '6' })])
  assert.match(stoolMatrixInsight(s), /Beberapa kombinasi/)
})
test('Temperature technical validity does not invent clinical limits or convert units', () => {
  for (const [v, expected] of [['37.2', 37.2], ['0', 0], ['-2', -2], ['.5', .5], [' 36 ', 36], ['', null], ['0x20', null], ['abc', null], ['Infinity', null], ['37 C', null]]) assert.equal(temperatureValue(v), expected)
})
test('Temperature calculates inclusive quartiles and Tukey whiskers without dropping extreme values', () => {
  const records = [36, 36, 37, 37, 38, 38, 100].map(temperature => Object.freeze(rec({ temperature })))
  const s = summarizeTemperature(records)
  assert.deepEqual(s.rows[0], { status: 'Diare', n: 7, q1: 36.5, median: 37, q3: 38, low: 36, high: 38, flagged: 1 })
  assert.equal(s.valid, 7)
  assert.equal(records.at(-1).temperature, 100)
})
test('Temperature keeps missing and invalid values separate from missing and invalid status', () => {
  const s = summarizeTemperature([...many(5), rec({ temperature: '', diarrheaStatus: '' }), rec({ temperature: 'bad' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'bad' })])
  assert.deepEqual([s.valid, s.missing, s.invalid, s.missingStatus, s.invalidStatus], [5, 1, 1, 1, 1])
  assert.match(temperatureCoverage(s), /Suhu kosong: 1; tidak valid: 1/)
})
test('Temperature comparisons respect filtered samples, zero IQR and small groups', () => {
  const records = [...many(5, { temperature: '37' }), ...many(5, { temperature: '36', diarrheaStatus: 'Tidak Diare' })]
  const s = summarizeTemperature(records)
  assert.equal(s.rows[0].q1, s.rows[0].q3)
  assert.match(temperatureInsight(s.rows), /Diare.*selisih 1/)
  assert.equal(summarizeTemperature(records.slice(0, 3)).rows.length, 0)
  assert.equal(summarizeTemperature(records.slice(0, 3)).suppressed, 1)
  assert.match(temperatureInsight(summarizeTemperature([]).rows), /Belum/)
})
