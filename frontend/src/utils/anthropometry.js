import { normalizeSex, getAnalyticsAgeGroup } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'

export const ANTHROPOMETRY_FIELDS = Object.freeze({
  weightKg: { label: 'Berat badan', unit: 'kg' },
  heightCm: { label: 'Tinggi badan', unit: 'cm' },
})

// Linear interpolation, equivalent to the inclusive sample quantile convention.
export function quantile(sorted, p) {
  if (!sorted.length) return null
  const position = (sorted.length - 1) * p
  const left = Math.floor(position)
  const right = Math.ceil(position)
  return sorted[left] + (sorted[right] - sorted[left]) * (position - left)
}

export function summarizeAnthropometry(records, field, minCount = MIN_AGGREGATE_COUNT) {
  if (!Object.hasOwn(ANTHROPOMETRY_FIELDS, field)) throw new Error('Indikator antropometri tidak dikenali')
  const groups = new Map()
  let missing = 0
  let invalid = 0
  let unknownProfile = 0
  for (const record of records) {
    const raw = String(record[field] ?? '').trim()
    if (!raw) { missing += 1; continue }
    const value = Number(raw)
    if (!Number.isFinite(value) || value <= 0) { invalid += 1; continue }
    const ageGroup = getAnalyticsAgeGroup(record.ageMonths)
    const sex = normalizeSex(record.sex)
    if (ageGroup === 'Tidak diketahui' || ageGroup === 'Tidak valid' || !sex) {
      unknownProfile += 1
      continue
    }
    const age = Number(record.ageMonths)
    const key = `${age}-${sex}`
    if (!groups.has(key)) groups.set(key, { key, age, sex, values: [] })
    groups.get(key).values.push(value)
  }
  let suppressed = 0
  let suppressedRecords = 0
  const rows = []
  for (const { key, age, sex, values } of groups.values()) {
    if (values.length < minCount) { suppressed += 1; suppressedRecords += values.length; continue }
    const sorted = [...values].sort((a, b) => a - b)
    const q1 = quantile(sorted, .25)
    const median = quantile(sorted, .5)
    const q3 = quantile(sorted, .75)
    const iqr = q3 - q1
    // Descriptive flag per age-month and sex. Do not alter or discard values.
    const flagged = sorted.filter((v) => v < q1 - 1.5 * iqr || v > q3 + 1.5 * iqr).length
    rows.push({ key, age, sex, n: sorted.length, q1, median, q3, flagged })
  }
  rows.sort((a, b) => a.age - b.age || a.sex.localeCompare(b.sex))
  return {
    total: records.length, missing, invalid, unknownProfile, suppressed, suppressedRecords, rows,
    displayed: rows.reduce((sum, row) => sum + row.n, 0),
    flagged: rows.reduce((sum, row) => sum + row.flagged, 0),
  }
}

export function getAnthropometryInsight(rows, label) {
  if (!rows.length) return 'Belum tersedia kelompok yang dapat ditampilkan.'
  const ages = [...new Set(rows.map((row) => row.age))]
  if (ages.length === 1) return `Pengukuran yang ditampilkan hanya mencakup umur ${ages[0]} bulan.`
  const maxWidth = Math.max(...rows.map((row) => row.q3 - row.q1))
  const widest = rows.filter((row) => row.q3 - row.q1 === maxWidth)
  if (maxWidth === 0) return `Rentang kuartil ${label.toLowerCase()} pada seluruh kelompok yang tampil adalah nol.`
  if (widest.length !== 1) return `Beberapa kelompok umur dan jenis kelamin memiliki rentang kuartil ${label.toLowerCase()} terlebar yang sama.`
  const row = widest[0]
  const sex = row.sex === 'L' ? 'laki-laki' : 'perempuan'
  return `Rentang kuartil ${label.toLowerCase()} terlebar terlihat pada umur ${row.age} bulan (${sex}).`
}

export function getNumericScale(maximum) {
  const rough = Math.max(maximum, 1) / 4
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].map((v) => v * magnitude).find((v) => v >= rough)
  const intervals = Math.ceil(maximum / step) || 1
  return { max: intervals * step, ticks: Array.from({ length: intervals + 1 }, (_, i) => i * step) }
}
