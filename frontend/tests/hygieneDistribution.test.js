import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeHandwashing, summarizeImmunization, summarizeHygieneCombinations, hygieneCoverage, handwashingInsight, hygieneCombinationInsight, immunizationInsight, immunizationCategory } from '../src/utils/hygieneDistribution.js'

const rec = (extra = {}) => ({ waterCooked: 'Ya', handwashing: 'Ya', rotavirus: 'Ya', diarrheaStatus: 'Diare', ...extra })
const many = (n, extra) => Array.from({ length: n }, () => rec(extra))
const twoStatuses = (d, t, extra = {}) => [...many(d, extra), ...many(t, { ...extra, diarrheaStatus: 'Tidak Diare' })]

test('Handwashing uses a separate valid denominator for each Ya/Tidak category', () => {
  const summary = summarizeHandwashing([...twoStatuses(15, 5), ...twoStatuses(5, 15, { handwashing: 'Tidak' })])
  assert.deepEqual(summary.slots.map(({ label, state, n, diarrheaPercent }) => [label, state, n, diarrheaPercent]), [['Ya', 'ready', 20, 75], ['Tidak', 'ready', 20, 25]])
  assert.equal(summary.valid, 40)
  assert.match(handwashingInsight(summary.rows), /Ya.*50 poin persentase/)
})
test('Handwashing preserves fixed categories and distinguishes hidden from empty', () => {
  const summary = summarizeHandwashing(many(4))
  assert.deepEqual(summary.slots, [{ label: 'Ya', state: 'suppressed' }, { label: 'Tidak', state: 'empty' }])
  assert.match(hygieneCoverage(summary), /1 kelompok disembunyikan/)
  assert.match(handwashingInsight(summary.rows), /belum/)
})
test('Handwashing counts missing and invalid factors/status separately', () => {
  const summary = summarizeHandwashing([...many(5), rec({ handwashing: '' }), rec({ handwashing: 'Sudah' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'lain' })])
  assert.deepEqual([summary.total, summary.valid, summary.missingFactor, summary.invalidFactor, summary.missingStatus, summary.invalidStatus], [9, 5, 1, 1, 1, 1])
  assert.equal(summary.rows[0].nonDiarrheaPercent, 0)
})
test('Heatmap always has four ordered independent cells with correct D/T/n/percentage', () => {
  const summary = summarizeHygieneCombinations([
    ...twoStatuses(5, 15), ...twoStatuses(10, 10, { handwashing: 'Tidak' }),
    ...twoStatuses(15, 5, { waterCooked: 'Tidak' }), ...twoStatuses(20, 5, { waterCooked: 'Tidak', handwashing: 'Tidak' }),
  ])
  assert.deepEqual(summary.cells.map(c => [c.water, c.hands, c.n, c.diarrhea, c.nonDiarrhea, c.diarrheaPercent]), [['Ya', 'Ya', 20, 5, 15, 25], ['Ya', 'Tidak', 20, 10, 10, 50], ['Tidak', 'Ya', 20, 15, 5, 75], ['Tidak', 'Tidak', 25, 20, 5, 80]])
  assert.equal(summary.valid, 85)
  assert.equal(summary.displayed, 85)
  assert.match(hygieneCombinationInsight(summary), /tidak dimasak.*Tidak.*80,0%/)
})
test('Heatmap distinguishes missing data, hidden cells, and valid zero proportion', () => {
  const summary = summarizeHygieneCombinations([...many(4), ...many(5, { handwashing: 'Tidak', diarrheaStatus: 'Tidak Diare' }), ...many(5, { waterCooked: 'Tidak' })])
  assert.deepEqual(summary.cells.map(c => c.state), ['suppressed', 'ready', 'ready', 'empty'])
  assert.deepEqual(summary.cells[0], { water: 'Ya', hands: 'Ya', state: 'suppressed' })
  assert.equal(summary.cells[1].diarrheaPercent, 0)
  assert.equal(summary.cells[2].diarrheaPercent, 100)
  assert.equal(summary.cells[3].diarrheaPercent, null)
  assert.match(hygieneCombinationInsight(summary), /Belum cukup/)
})
test('Heatmap accounts for missing and invalid records without duplicate exclusions', () => {
  const summary = summarizeHygieneCombinations([...many(5), rec({ waterCooked: '', handwashing: '', diarrheaStatus: '' }), rec({ waterCooked: 'lain' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'lain' })])
  assert.deepEqual([summary.total, summary.valid, summary.missingFactor, summary.invalidFactor, summary.missingStatus, summary.invalidStatus], [9, 5, 1, 1, 1, 1])
  assert.equal(summary.valid + summary.missingFactor + summary.invalidFactor + summary.missingStatus + summary.invalidStatus, summary.total)
})
test('Heatmap never reports a one-class cell as a comparative winner', () => {
  const summary = summarizeHygieneCombinations([...twoStatuses(5, 15), ...twoStatuses(15, 5, { handwashing: 'Tidak' }), ...many(20, { waterCooked: 'Tidak' })])
  assert.match(hygieneCombinationInsight(summary), /Air dimasak dan cuci tangan Tidak.*75,0%/)
})
test('Immunization retains both vocabularies without merging labels', () => {
  assert.equal(immunizationCategory(' Ya '), 'Ya')
  assert.equal(immunizationCategory(' sudah '), 'Sudah')
  assert.equal(immunizationCategory('BELUM'), 'Belum')
  assert.equal(immunizationCategory(''), null)
  const summary = summarizeImmunization(['Ya', 'Tidak', 'Sudah', 'Belum'].flatMap(rotavirus => twoStatuses(5, 5, { rotavirus })))
  assert.deepEqual(summary.rows.map(r => [r.label, r.n, r.diarrheaPercent]), [['Sudah', 10, 50], ['Belum', 10, 50], ['Ya', 10, 50], ['Tidak', 10, 50]])
  assert.equal(summary.valid, 40)
  assert.equal(summary.total, 40)
  assert.equal(summary.excludedCategory, 0)
  assert.match(hygieneCoverage(summary), /40 dari 40/)
  assert.equal(summarizeImmunization([rec({rotavirus: 'lain'})]).excludedCategory, 1)
  assert.match(immunizationInsight(summary.rows), /sama/)
})
test('Immunization percentages exclude missing status and report missing factor', () => {
  const summary = summarizeImmunization([...twoStatuses(15, 5), rec({ rotavirus: '' }), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'lain' })])
  assert.equal(summary.rows[0].diarrheaPercent, 75)
  assert.deepEqual([summary.total, summary.valid, summary.missingFactor, summary.missingStatus, summary.invalidStatus], [23, 20, 1, 1, 1])
})
test('Small positive counts are hidden; no suppressed cell counts enter the story', () => {
  const summary = summarizeHygieneCombinations(twoStatuses(15, 1))
  assert.equal(summary.suppressed, 1)
  assert.equal(summary.displayed, 0)
  assert.equal(summary.cells[0].n, undefined)
  assert.match(hygieneCoverage(summary), /^0 catatan valid ditampilkan/)
  assert.doesNotMatch(hygieneCombinationInsight(summary), /100%|93/)
  assert.equal(summarizeImmunization(twoStatuses(15, 1)).rows.length, 0)
})
test('Empty inputs and ties are handled without NaN or fabricated claims', () => {
  assert.equal(summarizeHygieneCombinations([]).cells.length, 4)
  assert.deepEqual(summarizeImmunization([]).rows, [])
  const summary = summarizeHygieneCombinations([...twoStatuses(5, 5), ...twoStatuses(5, 5, { handwashing: 'Tidak' })])
  assert.match(hygieneCombinationInsight(summary), /sama/)
  assert.match(handwashingInsight(summarizeHandwashing([...twoStatuses(5, 5), ...twoStatuses(5, 5, { handwashing: 'Tidak' })]).rows), /hampir sama/)
})
test('Aggregates use only the filtered records supplied, without mutating cleaned data', () => {
  const records = [...many(5), ...many(5, { handwashing: 'Tidak', rotavirus: 'Belum' })].map(Object.freeze)
  assert.equal(summarizeHygieneCombinations(records).valid, 10)
  assert.equal(summarizeHygieneCombinations(records.slice(5)).valid, 5)
  assert.equal(summarizeImmunization(records.slice(5)).rows[0].label, 'Belum')
  assert.equal(summarizeImmunization(records.slice(5)).excludedCategory, 0)
  assert.equal(records[0].rotavirus, 'Ya')
})
