import test from 'node:test'
import assert from 'node:assert/strict'
import {
  DEFAULT_ANALYTICS_FILTERS as defaults,
  AGE_60_LABEL,
  MISSING_LOCATION,
  getAnalyticsAgeGroup,
  getLocationOptions,
  locationLabel,
  normalizeSex,
  normalizeDiarrheaStatus,
  scopeAnalyticsRecords,
  updateAnalyticsFilters,
  countActiveAnalyticsFilters,
} from '../src/utils/analyticsFilters.js'

// Data sintetis untuk uji fungsi; bukan rekam kesehatan anak.
const records = Object.freeze([
  { id: 'A01', county: 'Toba', district: 'A', ageMonths: '12', sex: 'L', diarrheaStatus: 'Diare' },
  { id: 'A02', county: 'Toba', district: 'A', ageMonths: '13', sex: 'P', diarrheaStatus: 'Tidak Diare' },
  { id: 'A03', county: 'Tapanuli Utara', district: 'A', ageMonths: '60', sex: 'P', diarrheaStatus: 'Diare' },
  { id: 'A04', county: '', district: '', ageMonths: '', sex: '', diarrheaStatus: '' },
  { id: 'A05', county: 'Toba', district: '', ageMonths: '61', sex: 'L', diarrheaStatus: 'invalid' },
].map(Object.freeze))

test('Filter bawaan mempertahankan seluruh observasi dan status', () => {
  assert.deepEqual(scopeAnalyticsRecords(records, defaults), records)
  assert.equal(countActiveAnalyticsFilters(defaults), 0)
})

test('Filter kabupaten dan kecamatan menggunakan pasangan wilayah', () => {
  const result = scopeAnalyticsRecords(records, { ...defaults, county: 'Toba', district: 'A' })
  assert.deepEqual(result.map((record) => record.id), ['A01', 'A02'])
  assert.deepEqual(result.map((record) => record.diarrheaStatus), ['Diare', 'Tidak Diare'])
})

test('Perubahan kabupaten mereset pilihan kecamatan', () => {
  const current = { ...defaults, district: 'A' }
  const next = updateAnalyticsFilters(current, 'county', 'Toba')
  assert.equal(next.district, defaults.district)
  assert.equal(current.district, 'A')
})

test('Pilihan kecamatan sesuai kabupaten dan menyertakan wilayah kosong', () => {
  assert.deepEqual(getLocationOptions(records, 'district', 'Toba').map((option) => option.value), [defaults.district, 'A', MISSING_LOCATION])
  assert.equal(locationLabel(MISSING_LOCATION), 'Belum diketahui')
  assert.ok(getLocationOptions(records, 'county').some((option) => option.value === MISSING_LOCATION))
  assert.deepEqual(scopeAnalyticsRecords(records, { ...defaults, county: MISSING_LOCATION }).map((record) => record.id), ['A04'])
})

test('Kelompok umur memisahkan 60 bulan, data kosong dan nilai tidak valid', () => {
  const cases = [[0, '0–5 bulan'], [5, '0–5 bulan'], [6, '6–11 bulan'], [11, '6–11 bulan'], [12, '12–23 bulan'], [23, '12–23 bulan'], [24, '24–35 bulan'], [35, '24–35 bulan'], [36, '36–47 bulan'], [47, '36–47 bulan'], [48, '48–59 bulan'], [59, '48–59 bulan'], [60, AGE_60_LABEL], ['', 'Tidak diketahui'], [null, 'Tidak diketahui'], [61, 'Tidak valid'], [-1, 'Tidak valid'], [2.5, 'Tidak valid']]
  for (const [value, expected] of cases) assert.equal(getAnalyticsAgeGroup(value), expected)
  assert.deepEqual(scopeAnalyticsRecords(records, { ...defaults, ageGroup: AGE_60_LABEL }).map((record) => record.id), ['A03'])
})

test('Normalisasi status dan jenis kelamin tetap kompatibel dengan kode lama', () => {
  assert.equal(normalizeSex(' laki-laki '), 'L')
  assert.equal(normalizeSex('Perempuan'), 'P')
  assert.equal(normalizeSex(''), null)
  assert.equal(normalizeDiarrheaStatus(' Diare '), 'Diare')
  assert.equal(normalizeDiarrheaStatus('tidak diare'), 'Tidak Diare')
  assert.equal(normalizeDiarrheaStatus('invalid'), null)
  assert.deepEqual(scopeAnalyticsRecords(records, { ...defaults, sex: 'P' }).map((record) => record.id), ['A02', 'A03'])
})

test('Pencarian analitik berdasarkan wilayah, bukan ID pencatatan', () => {
  assert.equal(scopeAnalyticsRecords(records, { ...defaults, search: ' tObA ' }).length, 3)
  assert.equal(scopeAnalyticsRecords(records, { ...defaults, search: 'A01' }).length, 0)
  assert.equal(countActiveAnalyticsFilters({ ...defaults, search: '   ' }), 0)
})

test('Cakupan dari filter periode sebelumnya tidak diperluas', () => {
  assert.deepEqual(scopeAnalyticsRecords(records.slice(0, 2), { ...defaults, period: '30 hari' }), records.slice(0, 2))
  assert.deepEqual(scopeAnalyticsRecords([], defaults), [])
})

test('Reset mengembalikan filter tanpa mengubah record', () => {
  let filters = updateAnalyticsFilters(defaults, 'county', 'Toba')
  filters = updateAnalyticsFilters(filters, 'search', 'a')
  assert.equal(countActiveAnalyticsFilters(filters), 2)
  assert.equal(scopeAnalyticsRecords(records, defaults).length, 5)
  assert.equal(records[2].ageMonths, '60')
})
