// Filter analitik bekerja pada record yang diterima dashboard dari warehouse.
// Tidak mengubah data sumber di backend atau data warehouse.
export const DEFAULT_ANALYTICS_FILTERS = Object.freeze({
  county: 'Semua kabupaten',
  district: 'Semua kecamatan',
  period: 'Semua data',
  ageGroup: 'Semua kelompok',
  sex: 'Semua',
  search: '',
})

export const MISSING_LOCATION = '__missing_location__'
export const AGE_60_LABEL = '60 bulan (perlu konfirmasi)'
export const ANALYTICS_AGE_GROUPS = Object.freeze([
  '0–5 bulan', '6–11 bulan', '12–23 bulan', '24–35 bulan',
  '36–47 bulan', '48–59 bulan', AGE_60_LABEL,
  'Tidak diketahui', 'Tidak valid',
])

export function normalizeSex(value) {
  const normalized = String(value ?? '').trim().toLocaleLowerCase('id')
  if (['l', 'laki-laki', 'laki laki'].includes(normalized)) return 'L'
  if (['p', 'perempuan'].includes(normalized)) return 'P'
  return null
}

export function normalizeDiarrheaStatus(value) {
  const normalized = String(value ?? '').trim().toLocaleLowerCase('id')
  if (normalized === 'diare') return 'Diare'
  if (normalized === 'tidak diare') return 'Tidak Diare'
  return null
}

export function getAnalyticsAgeGroup(value) {
  const text = String(value ?? '').trim()
  if (!text) return 'Tidak diketahui'
  const months = Number(text)
  if (!Number.isInteger(months) || months < 0 || months > 60) return 'Tidak valid'
  if (months === 60) return AGE_60_LABEL
  if (months < 6) return '0–5 bulan'
  if (months < 12) return '6–11 bulan'
  if (months < 24) return '12–23 bulan'
  if (months < 36) return '24–35 bulan'
  if (months < 48) return '36–47 bulan'
  return '48–59 bulan'
}

function locationKey(value) {
  return String(value ?? '').trim() || MISSING_LOCATION
}

export function locationLabel(value) {
  return value === MISSING_LOCATION ? 'Belum diketahui' : value
}

export function getLocationOptions(records, field, county = DEFAULT_ANALYTICS_FILTERS.county) {
  const isCounty = field === 'county'
  const values = records
    .filter((record) => isCounty || county === DEFAULT_ANALYTICS_FILTERS.county
      || locationKey(record.county) === county)
    .map((record) => locationKey(record[field]))
  const distinct = [...new Set(values)]
  const options = distinct.filter((value) => value !== MISSING_LOCATION)
    .sort((a, b) => a.localeCompare(b, 'id'))
  if (distinct.includes(MISSING_LOCATION)) options.push(MISSING_LOCATION)
  return [DEFAULT_ANALYTICS_FILTERS[field], ...options]
    .map((value) => ({ value, label: locationLabel(value) }))
}

// Periode sudah diterapkan oleh periodRecords di App.jsx.
// Filter status tidak diterapkan agar kedua kelas tetap dapat dibandingkan.
export function scopeAnalyticsRecords(periodRecords, filters) {
  const query = filters.search.trim().toLocaleLowerCase('id')
  return periodRecords.filter((record) => {
    const countyMatch = filters.county === DEFAULT_ANALYTICS_FILTERS.county
      || locationKey(record.county) === filters.county
    const districtMatch = filters.district === DEFAULT_ANALYTICS_FILTERS.district
      || locationKey(record.district) === filters.district
    const ageMatch = filters.ageGroup === DEFAULT_ANALYTICS_FILTERS.ageGroup
      || getAnalyticsAgeGroup(record.ageMonths) === filters.ageGroup
    const sexMatch = filters.sex === DEFAULT_ANALYTICS_FILTERS.sex
      || (normalizeSex(record.sex) || 'Tidak diketahui') === filters.sex
    const searchMatch = !query || [record.county, record.district].some((value) =>
      String(value ?? '').trim().toLocaleLowerCase('id').includes(query))
    return countyMatch && districtMatch && ageMatch && sexMatch && searchMatch
  })
}

export function updateAnalyticsFilters(current, field, value) {
  return {
    ...current,
    [field]: value,
    ...(field === 'county' ? { district: DEFAULT_ANALYTICS_FILTERS.district } : {}),
  }
}

export function countActiveAnalyticsFilters(filters) {
  return Object.keys(DEFAULT_ANALYTICS_FILTERS).filter((key) =>
    (key === 'search' ? filters[key].trim() : filters[key]) !== DEFAULT_ANALYTICS_FILTERS[key]
  ).length
}
