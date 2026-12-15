import test from 'node:test'
import assert from 'node:assert/strict'
import { DASHBOARD_COLUMNS, getDashboardData, getDashboardKPI } from '../src/services/api.js'
import { DEFAULT_ANALYTICS_FILTERS } from '../src/utils/analyticsFilters.js'
import { buildDatasetCsv } from '../src/utils/reportSummary.js'

const fixtureID = 'ANK-PRIVACY-TEST'
const identifierFields = { id: fixtureID, id_balita: fixtureID, 'ID BALITA': fixtureID, balitaKey: 1 }

test('dashboard accepts the identifier-free response and excludes legacy identifiers from CSV', async (t) => {
  const record = {
    ...Object.fromEntries(Object.values(DASHBOARD_COLUMNS).map(field => [field, ''])),
    ageMonths: '12', diagnosisDate: 'April',
  }
  assert.equal(Object.keys(record).length, 20)
  const responses = [
    { records: [record] },
    { records: [{ ...record, ...identifierFields }], id_balita: fixtureID },
  ]
  t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(url, '/api/dashboard/data')
    return Response.json(responses.shift())
  })

  assert.deepEqual(await getDashboardData(), { records: [record] })
  const legacy = await getDashboardData()
  assert.deepEqual(legacy, { records: [record] })
  for (const key of Object.keys(identifierFields)) {
    assert.equal(Object.hasOwn(legacy.records[0], key), false)
  }
  const csv = buildDatasetCsv(legacy.records, DASHBOARD_COLUMNS)
  assert.doesNotMatch(csv, /ID BALITA|ANK-PRIVACY-TEST/)
  assert.match(csv, /"April"/)
})

test('dashboard KPI exposes aggregate counts even if the payload contains an identifier', async (t) => {
  const summary = {
    recordCount: 3, uniqueBalita: 1, completeDiagnosisDates: 1,
    averageAge: 12, averageWeight: null,
  }
  t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(new URL(url, 'http://localhost').pathname, '/api/dashboard/kpi')
    return Response.json({ ...summary, ...identifierFields, records: [{ ...identifierFields }] })
  })

  assert.deepEqual(await getDashboardKPI(DEFAULT_ANALYTICS_FILTERS), summary)
})
