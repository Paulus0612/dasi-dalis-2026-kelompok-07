import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeImmunizationAge, immunizationAgeCoverage, immunizationAgeInsight } from '../src/utils/immunizationAge.js'

const many = (n, ageMonths, rotavirus, diarrheaStatus = '') => Array.from({ length: n }, () => Object.freeze({ ageMonths, rotavirus, diarrheaStatus }))

test('Immunization age denominator is explicit Ya/Tidak within each age group, independent of outcome', () => {
  const records = [...many(15, 4, 'Ya'), ...many(5, 4, 'Tidak', 'Diare'), ...many(5, 8, 'Ya', 'lain'), ...many(15, 8, 'Tidak'), ...many(14, 4, 'lain')]
  const summary = summarizeImmunizationAge(records)
  assert.equal(summary.valid, 40)
  assert.equal(summary.excludedCategory, 14)
  assert.deepEqual(summary.rows.map(r => [r.age, r.n, ...r.segments.map(segment => segment.percent)]), [['0–5 bulan', 20, 75, 25], ['6–11 bulan', 20, 25, 75]])
  assert.match(immunizationAgeInsight(summary), /0–5 bulan.*75,0%/)
  assert.match(immunizationAgeCoverage(summary), /14 catatan kategori lain/)
})
test('Age 60 is preserved separately; missing and invalid values are excluded once', () => {
  const summary = summarizeImmunizationAge([...many(5, 60, 'Ya'), ...many(1, 61, 'Ya'), ...many(1, '', 'Tidak'), ...many(1, '', ''), ...many(1, '', 'lain')])
  assert.match(summary.rows[0].age, /^60 bulan/)
  assert.equal(summary.rows[0].segments[0].percent, 100)
  assert.deepEqual([summary.valid, summary.excludedCategory, summary.missingImmunization, summary.missingAge, summary.invalidAge], [5, 1, 1, 1, 1])
})
test('Small groups never expose cell values and empty input is safe', () => {
  const summary = summarizeImmunizationAge([...many(7, 3, 'Ya'), ...many(1, 3, 'Tidak')])
  assert.equal(summary.suppressed, 1)
  assert.deepEqual(summary.rows, [{ age: '0–5 bulan', state: 'suppressed' }])
  assert.equal(summary.displayed, 0)
  assert.match(immunizationAgeInsight(summary), /Belum/)
  assert.deepEqual(summarizeImmunizationAge([]).rows, [])
})
test('Equal maximum age percentages are not assigned an arbitrary winner', () => {
  const summary = summarizeImmunizationAge([...many(5, 3, 'Ya'), ...many(5, 3, 'Tidak'), ...many(5, 12, 'Ya'), ...many(5, 12, 'Tidak')])
  assert.match(immunizationAgeInsight(summary), /sama/)
})

test('Sudah and Belum work alone, with case and whitespace, and retain small-cell protection', () => {
  const summary = summarizeImmunizationAge([...many(15, 8, ' SUDAH '), ...many(5, 8, 'Belum'), ...many(3, 60, 'Belum')])
  assert.deepEqual(summary.labels, ['Sudah', 'Belum'])
  assert.deepEqual(summary.rows[0].segments, [
    { label: 'Sudah', count: 15, percent: 75 }, { label: 'Belum', count: 5, percent: 25 },
  ])
  assert.equal(summary.displayed, 20)
  assert.equal(summary.valid, 23)
  assert.equal(summary.excludedCategory, 0)
  assert.equal(summary.rows[1].state, 'suppressed')
  assert.equal(summary.rows[1].segments, undefined)
  assert.match(immunizationAgeInsight(summary), /Sudah/)
})

test('mixed labels use one age denominator and suppress a small segment across all labels', () => {
  const labels = ['Sudah', 'Belum', 'Ya', 'Tidak']
  const group = labels.flatMap(label => many(5, 9, label))
  const summary = summarizeImmunizationAge(group)
  assert.deepEqual(summary.labels, labels)
  assert.deepEqual(summary.rows[0].segments.map(s => s.percent), [25, 25, 25, 25])
  assert.match(immunizationAgeInsight(summary), /terpisah/)
  assert.equal(summarizeImmunizationAge(group.slice(1)).displayed, 0)
})
