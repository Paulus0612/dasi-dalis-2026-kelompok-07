import test from 'node:test'
import assert from 'node:assert/strict'
import { summarizeReportEvidence, REPORT_COMPARE_MIN, reportHighestText } from '../src/utils/reportEvidence.js'
import { summarizeReport, buildReportCsv } from '../src/utils/reportSummary.js'

const group = (d, t, extra = {}) => [...Array.from({ length: d }, () => 'Diare'), ...Array.from({ length: t }, () => 'Tidak Diare')].map(diarrheaStatus => Object.freeze({
  id: 'private-id', ageMonths: '18', sex: 'L', county: 'Toba', district: 'A', diarrheaStatus,
  diagnosisDate: '2025-02-01', foodType: '', mealFrequency: '', waterSource: '', waterCooked: '', handwashing: '', rotavirus: '', stoolShape: '', stoolFrequency: '', temperature: '', weightKg: '', heightCm: '', ...extra,
}))
const factor = (evidence, key) => evidence.factors.find(item => item.key === key)

test('highest category and largest within-factor contrast are different measures', () => {
  const records = [...group(90, 10, { foodType: 'A', waterCooked: 'Ya' }), ...group(80, 20, { foodType: 'B', waterCooked: 'Ya' }), ...group(20, 80, { waterCooked: 'Tidak' }), ...group(95, 5, { foodType: 'C' })]
  const evidence = summarizeReportEvidence(records)
  assert.equal(evidence.factors.length, 6)
  assert.equal(evidence.strongest.length, 1)
  assert.equal(evidence.strongest[0].key, 'water')
  assert.equal(evidence.strongest[0].range.gap, 65)
  assert.equal(evidence.highest.length, 1)
  assert.equal(evidence.highest[0].factorKey, 'food')
  assert.equal(evidence.highest[0].label, 'C')
  assert.equal(evidence.maxRate, 95)
  assert.match(evidence.conclusion, /bukan bukti/)
  assert.match(reportHighestText(evidence), /95 dari 100/)
})

test('each category denominator is valid status count, not total dataset size', () => {
  const records = [...group(15, 5, { foodType: 'A' }), ...group(10, 10, { foodType: 'B' }), ...group(5, 5), ...group(5, 0, { foodType: 'A', diarrheaStatus: '' })]
  const food = factor(summarizeReportEvidence(records), 'food')
  assert.equal(food.range.gap, 25)
  assert.equal(food.range.high.n, 20)
  assert.equal(food.range.high.diarrhea, 15)
  assert.match(food.coverage, /40 dari 55/)
})

test('small categories do not determine headline and retain existing display policy', () => {
  const records = [...group(15, 5, { waterSource: 'A' }), ...group(5, 15, { waterSource: 'B' }), ...group(10, 0, { waterSource: 'C' }), ...group(5, 1, { waterSource: 'Hidden' })]
  const evidence = summarizeReportEvidence(records)
  const source = factor(evidence, 'source')
  assert.equal(evidence.comparisonMin, REPORT_COMPARE_MIN)
  assert.equal(source.range.high.label, 'A')
  assert.equal(source.rows.find(row => row.label === 'C').eligible, false)
  assert.equal(source.rows.some(row => row.label === 'Hidden'), false)
  assert.equal(evidence.maxRate, 75)
})

test('rotavirus evidence includes both label pairs without merging', () => {
  const records = [...group(15, 5, { rotavirus: 'Ya' }), ...group(5, 15, { rotavirus: 'Tidak' }), ...group(80, 20, { rotavirus: 'Sudah' }), ...group(80, 20, { rotavirus: 'Belum' })]
  const vaccine = factor(summarizeReportEvidence(records), 'vaccine')
  assert.deepEqual(vaccine.rows.map(row => [row.label, row.n]), [['Sudah', 100], ['Belum', 100], ['Ya', 20], ['Tidak', 20]])
  assert.equal(vaccine.range.gap, 55)
  assert.match(vaccine.coverage, /240 dari 240/)
})

test('ties are retained at displayed precision instead of arbitrary winner selection', () => {
  const evidence = summarizeReportEvidence([...group(15, 5, { waterCooked: 'Ya', handwashing: 'Ya' }), ...group(5, 15, { waterCooked: 'Tidak', handwashing: 'Tidak' })])
  assert.equal(evidence.strongest.length, 2)
  assert.equal(evidence.highest.length, 2)
  assert.match(reportHighestText(evidence), /2 kategori/)
})

test('equal proportions do not produce a strongest factor', () => {
  const evidence = summarizeReportEvidence([...group(10, 10, { waterCooked: 'Ya' }), ...group(10, 10, { waterCooked: 'Tidak' })])
  assert.equal(factor(evidence, 'water').range.gap, 0)
  assert.equal(evidence.strongest.length, 0)
  assert.match(evidence.conclusion, /Tidak terdapat perbedaan/)
})

test('empty and single-status scopes have no comparative headlines', () => {
  for (const records of [[], [...group(40, 0, { foodType: 'A' }), ...group(40, 0, { foodType: 'B' })]]) {
    const evidence = summarizeReportEvidence(records)
    assert.equal(evidence.maxRate, null)
    assert.equal(evidence.strongest.length, 0)
    assert.equal(evidence.factors.every(item => item.range === null), true)
  }
})

test('suppressed and absent binary categories are distinguished without counts', () => {
  const water = factor(summarizeReportEvidence([...group(5, 1, { waterCooked: 'Ya' }), ...group(20, 20)]), 'water')
  assert.deepEqual(water.rows.map(row => row.state), ['suppressed', 'empty'])
  assert.ok(water.rows.every(row => row.n === undefined && row.percent === undefined))
})

test('report CSV contains rekap, valid counts, conclusions and no individual records', () => {
  const records = [...group(15, 5, { foodType: 'A' }), ...group(5, 15, { foodType: 'B' })]
  const summary = summarizeReport(records, { Suhu: 'temperature' })
  const csv = buildReportCsv(summary, [], '12 Desember 2026')
  assert.match(csv, /"Kategori faktor","Jenis makanan: A","75,0%","15","20"/)
  assert.match(csv, /"Kesimpulan","Interpretasi hasil"/)
  assert.match(csv, /"Interpretasi","Perbandingan faktor"/)
  assert.doesNotMatch(csv, /private-id/)
  assert.equal(summary.findings.length, 5)
  assert.ok(summary.findings.every(item => item.detail))
})

test('higher configured privacy threshold also raises the highlight threshold', () => {
  const evidence = summarizeReportEvidence([...group(40, 40, { foodType: 'A' }), ...group(40, 40, { foodType: 'B' })], 25)
  assert.equal(evidence.comparisonMin, 25)
  assert.ok(evidence.highest.every(row => row.n >= 25))
})
