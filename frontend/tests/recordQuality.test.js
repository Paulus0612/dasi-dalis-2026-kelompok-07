import test from 'node:test'
import assert from 'node:assert/strict'
import { DATE_PRECISIONS, summarizeDateCompleteness, dateCompletenessInsight, summarizeColumnCompleteness, columnCompletenessInsight, summarizeFamilyComparison, familyComparisonInsight } from '../src/utils/recordQuality.js'
import { summarizeDiagnosisTrend } from '../src/utils/diagnosisTrend.js'

const rec = (extra = {}) => ({ diagnosisDate: '01/01/2025', diarrheaStatus: 'Diare', waterCooked: 'Ya', handwashing: 'Ya', rotavirus: 'Ya', id: 'test', ageMonths: '0', bloodPressure: '', ...extra })
const many = (n, extra) => Array.from({ length: n }, () => rec(extra))
const twoStatuses = (d, t, extra = {}) => [...many(d, extra), ...many(t, { ...extra, diarrheaStatus: 'Tidak Diare' })]
const columns = { 'ID BALITA': 'id', 'Umur (bulan)': 'ageMonths', TD: 'bloodPressure', 'Tgl Diagnosa': 'diagnosisDate' }

test('Date precision uses all valid statuses as the denominator, including missing dates', () => {
  const summary = summarizeDateCompleteness([...many(15), ...many(5, { diagnosisDate: 'Januari' }), ...many(5, { diagnosisDate: '' }), ...many(5, { diagnosisDate: '31/02/2025' }), ...many(10, { diarrheaStatus: 'Tidak Diare' })])
  const [d, t] = summary.rows
  assert.equal(d.n, 30)
  assert.equal(t.n, 10)
  assert.deepEqual(d.segments.map(s => [s.key, s.count]), [['complete', 15], ['monthOnly', 5], ['missing', 5], ['invalid', 5]])
  assert.equal(d.segments[0].percent, 50)
  assert.equal(t.segments[0].percent, 100)
  assert.equal(summary.valid, 40)
  assert.match(dateCompletenessInsight(summary), /Tidak Diare.*50 poin persentase/)
})
test('Date completeness agrees with the diagnosis trend parser, including leap dates', () => {
  const records = ['29/02/2024','29/02/2025','Mei','12','','03/10/2025','2025-10-03'].flatMap(diagnosisDate => many(5, { diagnosisDate }))
  const trend = summarizeDiagnosisTrend(records)
  const date = summarizeDateCompleteness(records).rows[0]
  for (const { key } of DATE_PRECISIONS) assert.equal(date.segments.find(s => s.key === key).count, trend[key])
})
test('Missing and invalid status are reported separately and excluded from date denominators', () => {
  const summary = summarizeDateCompleteness([...many(5), rec({ diarrheaStatus: '' }), rec({ diarrheaStatus: 'lain' })])
  assert.deepEqual([summary.total, summary.valid, summary.missingStatus, summary.invalidStatus], [7,5,1,1])
  assert.equal(summary.rows[0].segments[0].percent, 100)
  assert.deepEqual(summary.rows[1], { label: 'Tidak Diare', state: 'empty' })
})
test('Date chart distinguishes empty and suppressed and removes counts from hidden rows', () => {
  const summary = summarizeDateCompleteness([...many(10), rec({ diagnosisDate: '' })])
  assert.deepEqual(summary.rows, [{ label: 'Diare', state: 'suppressed' }, { label: 'Tidak Diare', state: 'empty' }])
  assert.equal(summary.displayed, 0)
  assert.match(dateCompletenessInsight(summary), /Belum/)
})
test('Date insight handles equal proportions and single group without fabricated comparisons', () => {
  assert.match(dateCompletenessInsight(summarizeDateCompleteness(twoStatuses(10, 5))), /hampir sama/)
  assert.match(dateCompletenessInsight(summarizeDateCompleteness(many(5))), /100,0%.*Diare/)
})
test('Column audit uses supplied column mapping and all filtered observations; zero is not blank', () => {
  const records = [...many(5, { ageMonths: 0, bloodPressure: '80/60' }), ...many(5, { ageMonths: ' ', bloodPressure: '' })]
  const result = summarizeColumnCompleteness(records, columns)
  assert.equal(result.rows.length, Object.keys(columns).length)
  const age = result.rows.find(row => row.field === 'ageMonths')
  assert.deepEqual([age.missing, age.n, age.percent], [5,10,50])
  assert.match(columnCompletenessInsight(result), /2 kolom.*50,0%/)
  assert.equal(result.rows.find(row => row.field === 'id').percent, 0)
})
test('Literal TD placeholder is separate from missing; already cleaned blanks remain missing', () => {
  const records = [...many(5, { bloodPressure: '.' }), ...many(5, { bloodPressure: '' }), ...many(10, { bloodPressure: '80/60' })]
  const td = summarizeColumnCompleteness(records, columns).rows.find(row => row.field === 'bloodPressure')
  assert.deepEqual([td.missing, td.invalid, td.n, td.percent], [5,5,20,25])
})
test('Audit does not guess values when the mapped field is absent; zero missing differs from N/A', () => {
  const result = summarizeColumnCompleteness(many(5), { ...columns, 'Not loaded': 'unknown' })
  assert.deepEqual(result.rows.find(row => row.field === 'unknown'), { label: 'Not loaded', field: 'unknown', index: 4, state: 'empty' })
  assert.equal(result.rows.find(row => row.field === 'id').percent, 0)
  assert.equal(result.unavailable, 1)
})
test('Audit masks small missing counts and small complements, without ranking hidden counts', () => {
  const records = [...many(9, { ageMonths: '', bloodPressure: '80/60' }), rec({ bloodPressure: '' })]
  const result = summarizeColumnCompleteness(records, columns)
  const hidden = result.rows.filter(row => row.state === 'suppressed')
  assert.deepEqual(hidden.map(row => row.field), ['ageMonths', 'bloodPressure'])
  assert.ok(hidden.every(row => !Object.hasOwn(row, 'missing') && !Object.hasOwn(row, 'percent')))
  assert.match(columnCompletenessInsight(result), /Tidak ditemukan/)
})
test('Family dot plots use separate valid denominators and preserve vaccine labels', () => {
  const records = [...twoStatuses(15,5), ...twoStatuses(5,15,{waterCooked:'Tidak',handwashing:'Tidak',rotavirus:'Tidak'}), ...many(10,{rotavirus:'Sudah',handwashing:''})]
  const [water, hands, vaccine] = summarizeFamilyComparison(records)
  assert.deepEqual([water.valid,hands.valid,vaccine.valid],[50,40,50])
  assert.deepEqual(vaccine.rows.map(row => [row.label,row.n,row.percent]),[['Sudah',10,100],['Belum',undefined,undefined],['Ya',20,75],['Tidak',20,25]])
  assert.ok(Math.abs(water.rows[0].percent - 100 * 25 / 30) < 1e-9)
  assert.equal(vaccine.excludedCategory,0)
  assert.equal(hands.missingFactor,10)
  assert.match(familyComparisonInsight([water,hands,vaccine]), /imunisasi rotavirus: Sudah.*100/)
})
test('Family comparison does not merge Sudah/Belum into Ya/Tidak and distinguishes hidden from empty', () => {
  const factors = summarizeFamilyComparison([...many(4), ...many(5,{rotavirus:'Belum'}), ...many(5,{rotavirus:'Sudah'})])
  const vaccine = factors.find(f => f.key === 'vaccine')
  assert.equal(vaccine.excludedCategory,0)
  assert.deepEqual(vaccine.rows.slice(2),[{label:'Ya',state:'suppressed'},{label:'Tidak',state:'empty'}])
  assert.equal(vaccine.displayed,10)
})
test('All three analyses respect filtered empty data and avoid mutation', () => {
  const records = many(5).map(Object.freeze)
  assert.equal(summarizeDateCompleteness(records).valid,5)
  assert.equal(summarizeColumnCompleteness(records.slice(0,0), columns).rows.length,4)
  assert.equal(summarizeColumnCompleteness(records.slice(0,0), columns).rows[0].state,'empty')
  assert.equal(summarizeFamilyComparison(records.slice(0,0))[0].rows[0].state,'empty')
  assert.match(familyComparisonInsight(summarizeFamilyComparison([])),/Belum/)
  assert.equal(records[0].rotavirus,'Ya')
})
