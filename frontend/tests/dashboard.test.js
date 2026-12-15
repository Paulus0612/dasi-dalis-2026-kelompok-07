import test from 'node:test'
import assert from 'node:assert/strict'
import { DASHBOARD_COLUMNS, getDashboardData, getDashboardKPI } from '../src/services/api.js'
import { buildDatasetCsv } from '../src/utils/reportSummary.js'
import { diagnosisDatePrecision } from '../src/utils/diagnosisTrend.js'

const emptyRecord = Object.fromEntries(Object.values(DASHBOARD_COLUMNS).map(field => [field, '']))

test('dashboard fetches the warehouse API and preserves date precision', async (t) => {
  const records = ['02/07/2025', 'April', ''].map(diagnosisDate => ({
    ...emptyRecord, ageMonths: '0', diagnosisDate, diarrheaStatus: 'Diare',
  }))
  const controller = new AbortController()
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/dashboard/data')
    assert.equal(options.signal, controller.signal)
    assert.equal(options.cache, 'no-store')
    return Response.json({ records })
  })
  const result = await getDashboardData(controller.signal)
  assert.deepEqual(result.records, records)
  assert.deepEqual(result.records.map(row => diagnosisDatePrecision(row.diagnosisDate).precision),
    ['complete', 'monthOnly', 'missing'])
})

test('an empty warehouse is distinct from malformed data and connection errors', async (t) => {
  const responses = [
    Response.json({ records: [] }),
    Response.json({}),
    Response.json({ records: [{ ageMonths: '0' }] }),
    Response.json({ error: 'Warehouse gagal dibaca.' }, { status: 503 }),
  ]
  t.mock.method(globalThis, 'fetch', async () => responses.shift())
  assert.deepEqual(await getDashboardData(), { records: [] })
  await assert.rejects(getDashboardData(), /Format data warehouse/)
  await assert.rejects(getDashboardData(), /Format data warehouse/)
  await assert.rejects(getDashboardData(), /Warehouse gagal dibaca/)
})

test('warehouse CSV keeps column order, blanks, month names and escaped text', () => {
  const csv = buildDatasetCsv([
    { age: '0', food: 'A, "B"', date: 'April' },
    { age: '2', food: '=1+1', date: '' },
  ], { Umur: 'age', Tanggal: 'date', Makanan: 'food' })
  assert.deepEqual(csv.split('\r\n'), [
    '\uFEFF"Umur","Tanggal","Makanan"',
    '"0","April","A, ""B"""',
    '"2","","\'=1+1"',
  ])
})

test('dashboard KPI sends the active filter scope and reads aggregate values', async (t) => {
  const filters = {
    county: 'Toba', district: '__missing_location__', period: '30 hari',
    ageGroup: '0–5 bulan', sex: 'P', search: ' Toba ',
  }
  const summary = {
    recordCount: 2, uniqueBalita: 1, completeDiagnosisDates: 1,
    averageAge: 0, averageWeight: null,
  }
  const controller = new AbortController()
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    const request = new URL(url, 'http://localhost')
    assert.equal(request.pathname, '/api/dashboard/kpi')
    assert.deepEqual(Object.fromEntries(request.searchParams), { ...filters, search: 'Toba' })
    assert.equal(options.signal, controller.signal)
    assert.equal(options.cache, 'no-store')
    return Response.json({ ...summary, diarrheaCount: 1 })
  })
  assert.deepEqual(await getDashboardKPI(filters, controller.signal), summary)
})

test('dashboard KPI rejects a malformed summary', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({ recordCount: 2 }))
  const filters = { county: '', district: '', period: '', ageGroup: '', sex: '', search: '' }
  await assert.rejects(getDashboardKPI(filters), /Format ringkasan KPI/)
})
