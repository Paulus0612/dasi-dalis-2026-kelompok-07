import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeReport, reportScope, buildReportCsv, REPORT_SOURCE } from '../src/utils/reportSummary.js'
import { DEFAULT_ANALYTICS_FILTERS, scopeAnalyticsRecords, MISSING_LOCATION } from '../src/utils/analyticsFilters.js'
const columns = { 'ID BALITA': 'id', Suhu: 'temperature', 'Tgl Diagnosa': 'diagnosisDate' }
const make = (n, changes = {}) => Array.from({ length: n }, (_, i) => Object.freeze({ id: `private-id-${i}`, ageMonths: '15', sex: 'L', county: 'Toba', district: 'A', foodType: 'Nasi', waterCooked: 'Ya', handwashing: 'Ya', rotavirus: 'Ya', stoolFrequency: '3', stoolShape: 'Cair', diagnosisDate: '01/02/2025', temperature: '', diarrheaStatus: 'Diare', ...changes }))

test('report status uses valid status denominator and date uses all observations', () => {
  const records = [...make(10), ...make(5, { diarrheaStatus: 'Tidak Diare', diagnosisDate: 'Februari' }), ...make(5, { diarrheaStatus: '', diagnosisDate: '' })]
  const result = summarizeReport(records, columns)
  assert.equal(result.state, 'ready')
  assert.deepEqual(result.metrics.map(m => [m.numerator, m.denominator]), [[20, 20], [10, 15], [5, 15], [10, 20]])
  assert.equal(result.findings.length, 5)
})
test('report hides small positive status and date groups without returning counts', () => {
  const summary = summarizeReport([...make(10), ...make(1, { diarrheaStatus: 'Tidak Diare', diagnosisDate: '' })], columns)
  for (const m of summary.metrics.slice(1)) assert.deepEqual([m.value, m.numerator, m.denominator], ['Disembunyikan', null, null])
})
test('report distinguishes empty, suppressed and no valid status', () => {
  assert.equal(summarizeReport([], columns).state, 'empty')
  assert.deepEqual(summarizeReport(make(2), columns), { state: 'suppressed', metrics: [], findings: [] })
  const summary = summarizeReport(make(5, { diarrheaStatus: '' }), columns)
  assert.equal(summary.metrics[1].value, 'N/A')
  assert.equal(summary.metrics[1].denominator, null)
})
test('report uses already filtered records and does not mutate source', () => {
  const records = [...make(10), ...make(5, { county: 'Tapanuli Utara' })]
  const filtered = scopeAnalyticsRecords(records, { ...DEFAULT_ANALYTICS_FILTERS, county: 'Toba' })
  assert.equal(summarizeReport(filtered, columns).metrics[0].numerator, 10)
  assert.equal(records.length, 15)
  assert.equal(records[0].id, 'private-id-0')
})
test('scope labels reuse existing location and sex mapping, without free text', () => {
  const scope = reportScope({ ...DEFAULT_ANALYTICS_FILTERS, county: MISSING_LOCATION, sex: 'P', search: 'private search' })
  assert.equal(scope[0].value, 'Belum diketahui')
  assert.equal(scope[4].value, 'Perempuan')
  assert.equal(scope[5].value, 'Aktif')
  assert.doesNotMatch(JSON.stringify(scope), /private search/)
})
test('CSV is aggregate only and escapes quotes and formula-like strings', () => {
  const summary = summarizeReport(make(10), columns)
  const csv = buildReportCsv(summary, [{ label: 'Kabupaten', value: '=SUM(1,2)' }, { label: 'Kecamatan', value: 'Nama "A"' }], '12 Desember 2026')
  assert.ok(csv.startsWith('\uFEFF'))
  assert.ok(csv.includes(REPORT_SOURCE))
  assert.ok(csv.includes('"\'=SUM(1,2)"'))
  assert.ok(csv.includes('Nama ""A""'))
  assert.doesNotMatch(csv, /private-id-/)
  assert.ok(csv.includes('"Ringkasan","Total observasi","10","10","10"'))
})
test('CSV is unavailable when report is empty or suppressed', () => {
  for (const records of [[], make(2)]) assert.equal(buildReportCsv(summarizeReport(records, columns), [], ''), '')
})
