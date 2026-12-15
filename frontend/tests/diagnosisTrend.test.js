import test from 'node:test'
import assert from 'node:assert/strict'
import { diagnosisDatePrecision, summarizeDiagnosisTrend, diagnosisLineSegments, diagnosisTrendInsight, diagnosisTrendCoverage } from '../src/utils/diagnosisTrend.js'
const rec = (diagnosisDate, diarrheaStatus = 'Diare') => ({ diagnosisDate, diarrheaStatus })
const many = (n, date, status) => Array.from({ length: n }, () => rec(date, status))
const two = (d, t, date) => [...many(d, date), ...many(t, date, 'Tidak Diare')]

test('Complete diagnosis dates use strict calendar validation and never infer partial dates', () => {
  assert.equal(diagnosisDatePrecision('29/02/2024').key, '2024-02')
  for (const raw of ['29/02/2025', '31/04/2024', '00/01/2024', '01/13/2024', '01/01/0000', '2024-02-01', '01/2024']) assert.equal(diagnosisDatePrecision(raw).precision, 'invalid')
  for (const raw of ['Januari', 'Des', '12', '03']) assert.equal(diagnosisDatePrecision(raw).precision, 'monthOnly')
  assert.equal(diagnosisDatePrecision(' ').precision, 'missing')
})
test('Monthly time series sorts calendar months across year boundaries and preserves N/A gaps', () => {
  const s = summarizeDiagnosisTrend([...two(6, 5, '01/02/2025'), ...two(10, 5, '12/12/2024')])
  assert.deepEqual(s.rows.map(r => [r.key, r.state, r.diarrhea, r.nonDiarrhea]), [['2024-12', 'ready', 10, 5], ['2025-01', 'empty', undefined, undefined], ['2025-02', 'ready', 6, 5]])
  assert.equal(s.displayed, 26)
  assert.match(diagnosisTrendInsight(s.rows), /Des 2024.*15 observasi/)
})
test('Monthly coverage separates missing, month-only and invalid dates and status exclusions', () => {
  const s = summarizeDiagnosisTrend([...two(5, 5, '01/02/2025'), rec('Januari'), rec(''), rec('31/04/2025'), rec('01/03/2025', ''), rec('01/04/2025', 'bad')])
  assert.deepEqual([s.total, s.complete, s.monthOnly, s.missing, s.invalid, s.missingStatus, s.invalidStatus, s.valid], [15, 12, 1, 1, 1, 1, 1, 10])
  assert.equal(s.rows.at(-1).state, 'empty')
  assert.match(diagnosisTrendCoverage(s), /Tidak tercakup: 5/)
})
test('Monthly privacy suppression does not publish the small counts and preserves legitimate zero classes', () => {
  const s = summarizeDiagnosisTrend([...two(10, 1, '01/01/2025'), ...many(5, '01/02/2025')])
  assert.deepEqual(s.rows[0], { key: '2025-01', state: 'suppressed' })
  assert.equal(s.rows[1].nonDiarrhea, 0)
  assert.equal(s.suppressed, 1)
  assert.equal(s.displayed, 5)
})
test('Line path breaks at both missing and suppressed months; zeros remain plotted', () => {
  const s = summarizeDiagnosisTrend([...two(10, 5, '01/01/2025'), ...many(6, '01/02/2025'), ...two(10, 1, '01/04/2025'), ...two(5, 5, '01/05/2025')])
  assert.deepEqual(diagnosisLineSegments(s.rows, 'nonDiarrhea'), [[{ index: 0, value: 5 }, { index: 1, value: 0 }], [{ index: 4, value: 5 }]])
})
test('Empty and all-partial dates generate no artificial months; ties are explicit', () => {
  assert.deepEqual(summarizeDiagnosisTrend([]).rows, [])
  assert.deepEqual(summarizeDiagnosisTrend([rec('Januari')]).rows, [])
  const s = summarizeDiagnosisTrend([...two(5, 5, '01/01/2025'), ...two(5, 5, '01/02/2025')])
  assert.match(diagnosisTrendInsight(s.rows), /sama/)
})
