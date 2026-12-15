import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const clean = (value) => String(value ?? '').trim()
const pct = (count, n) => n ? count / n * 100 : null
const small = (count, min) => count > 0 && count < min

// Match technical validity without assuming a recommended meal frequency.
export function mealFrequencyCategory(value) {
  const text = clean(value)
  if (!text) return null
  const n = Number(text)
  return /^\d+(?:\.0+)?$/.test(text) && Number.isSafeInteger(n) && n >= 0 ? String(n) : null
}

// Only apply the water-source mapping approved in M5. Protected wells remain distinct.
export function waterSourceCategory(value) {
  const text = clean(value)
  if (!text) return null
  const key = text.toLocaleLowerCase('id-ID')
  if (key === 'pdam' || key === 'air pdam') return 'Air PDAM'
  if (key === 'sumur' || key === 'air sumur') return 'Air sumur'
  if (key === 'air sumur terlindungi') return 'Air sumur terlindungi'
  return text
}

export function cookedWaterCategory(value) {
  const key = clean(value).toLocaleLowerCase('id-ID')
  if (key === 'ya') return 'Ya'
  if (key === 'tidak') return 'Tidak'
  return null
}

// All counts refer to cleaned observations. Each group's percentages use D + T.
// Keep category and status exclusions separate; no imputation or raw data changes.
export function summarizeFactorStatus(records, field, categorize, minCount = MIN_AGGREGATE_COUNT) {
  const groups = new Map()
  const result = { total: records.length, missingFactor: 0, invalidFactor: 0, missingStatus: 0, invalidStatus: 0, valid: 0, displayed: 0, suppressed: 0, suppressedLabels: [], rows: [] }
  for (const record of records) {
    const raw = clean(record[field])
    if (!raw) { result.missingFactor++; continue }
    const label = categorize(raw)
    if (label === null) { result.invalidFactor++; continue }
    const statusRaw = clean(record.diarrheaStatus)
    const status = normalizeDiarrheaStatus(statusRaw)
    if (!status) { if (statusRaw) result.invalidStatus++; else result.missingStatus++; continue }
    if (!groups.has(label)) groups.set(label, { label, diarrhea: 0, nonDiarrhea: 0 })
    const row = groups.get(label)
    row[status === 'Diare' ? 'diarrhea' : 'nonDiarrhea']++
    result.valid++
  }
  for (const row of groups.values()) {
    const n = row.diarrhea + row.nonDiarrhea
    // Provisional internal threshold; not a release policy.
    if (n < minCount || small(row.diarrhea, minCount) || small(row.nonDiarrhea, minCount)) {
      result.suppressed++; result.suppressedLabels.push(row.label); continue
    }
    result.rows.push({ ...row, n, total: n, missing: 0, invalid: 0,
      share: pct(n, result.valid), diarrheaPercent: pct(row.diarrhea, n), nonDiarrheaPercent: pct(row.nonDiarrhea, n) })
    result.displayed += n
  }
  return result
}

export function summarizeMealFrequency(records, minCount = MIN_AGGREGATE_COUNT) {
  const result = summarizeFactorStatus(records, 'mealFrequency', mealFrequencyCategory, minCount)
  result.rows.sort((a, b) => Number(a.label) - Number(b.label))
  return result
}

export function summarizeWaterSource(records, minCount = MIN_AGGREGATE_COUNT) {
  const result = summarizeFactorStatus(records, 'waterSource', waterSourceCategory, minCount)
  result.rows.sort((a, b) => b.n - a.n || a.label.localeCompare(b.label, 'id-ID'))
  return result
}

export function summarizeCookedWater(records, minCount = MIN_AGGREGATE_COUNT) {
  const result = summarizeFactorStatus(records, 'waterCooked', cookedWaterCategory, minCount)
  result.rows.sort((a, b) => ['Ya', 'Tidak'].indexOf(a.label) - ['Ya', 'Tidak'].indexOf(b.label))
  return result
}

export function factorCoverage(summary) {
  const omitted = summary.missingFactor + summary.invalidFactor + summary.missingStatus + summary.invalidStatus
  return `${formatStatusCount(summary.displayed)} dari ${formatStatusCount(summary.valid)} catatan valid ditampilkan.${omitted ? ` Tidak tercakup: ${formatStatusCount(omitted)} (variabel kosong: ${formatStatusCount(summary.missingFactor)}, tidak valid: ${formatStatusCount(summary.invalidFactor)}; status kosong: ${formatStatusCount(summary.missingStatus)}, tidak valid: ${formatStatusCount(summary.invalidStatus)}).` : ''}${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
}

export function mealFrequencyInsight(rows) {
  if (!rows.length) return 'Belum ada frekuensi makan yang dapat ditampilkan.'
  const max = Math.max(...rows.map((r) => r.n))
  const winners = rows.filter((r) => r.n === max)
  if (winners.length > 1) return 'Beberapa frekuensi makan memiliki jumlah catatan tertinggi yang sama.'
  return `Frekuensi makan ${winners[0].label} kali memiliki ${formatStatusCount(max)} catatan, terbanyak di antara kelompok yang tampil.`
}

export function waterSourceInsight(rows) {
  if (!rows.length) return 'Belum ada kategori sumber air yang dapat ditampilkan.'
  if (rows.length === 1) return `${rows[0].label} memiliki proporsi catatan Diare sebesar ${formatStatusPercent(rows[0].diarrheaPercent)}.`
  const max = Math.max(...rows.map((r) => r.diarrheaPercent))
  const winners = rows.filter((r) => Math.abs(r.diarrheaPercent - max) < 1e-9)
  if (winners.length > 1) return 'Beberapa sumber air memiliki proporsi catatan Diare tertinggi yang sama.'
  return `${winners[0].label} memiliki proporsi catatan Diare tertinggi di antara kategori yang tampil (${formatStatusPercent(max)}).`
}

export function cookedWaterInsight(rows) {
  const yes = rows.find((r) => r.label === 'Ya')
  const no = rows.find((r) => r.label === 'Tidak')
  if (!yes || !no) return 'Perbandingan kedua kelompok belum dapat ditampilkan secara lengkap.'
  const gap = yes.diarrheaPercent - no.diarrheaPercent
  if (Math.abs(gap) < 0.05) return 'Proporsi catatan Diare pada kedua kelompok hampir sama.'
  return `Proporsi catatan Diare lebih tinggi pada kelompok air ${gap > 0 ? 'dimasak' : 'tidak dimasak'}, dengan selisih ${Math.abs(gap).toLocaleString('id-ID', { maximumFractionDigits: 1 })} poin persentase.`
}
