import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { mealFrequencyCategory, summarizeFactorStatus } from './familyHealthDistribution.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const clean = value => String(value ?? '').trim()
const small = (count, min) => count > 0 && count < min
const percent = (count, n) => n ? count / n * 100 : null

// Only technically valid non-negative integers; no clinical cutoffs or imputation.
export const stoolFrequencyCategory = mealFrequencyCategory
export function stoolShapeCategory(value) {
  return clean(value) || null
}

// Unlike meal frequency, the proportion denominator here is the whole valid
// distribution within a diarrhea status, NOT the total at each frequency.
export function summarizeStoolFrequency(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, valid: 0, displayed: 0, missingFactor: 0, invalidFactor: 0, missingStatus: 0, invalidStatus: 0, suppressed: 0, diarrheaTotal: 0, nonDiarrheaTotal: 0, rows: [] }
  const groups = new Map()
  for (const record of records) {
    const raw = clean(record.stoolFrequency)
    if (!raw) { summary.missingFactor++; continue }
    const frequency = stoolFrequencyCategory(raw)
    if (frequency === null) { summary.invalidFactor++; continue }
    const status = normalizeDiarrheaStatus(record.diarrheaStatus)
    if (!status) { if (clean(record.diarrheaStatus)) summary.invalidStatus++; else summary.missingStatus++; continue }
    if (!groups.has(frequency)) groups.set(frequency, { frequency: Number(frequency), diarrhea: 0, nonDiarrhea: 0 })
    const row = groups.get(frequency)
    if (status === 'Diare') { row.diarrhea++; summary.diarrheaTotal++ }
    else { row.nonDiarrhea++; summary.nonDiarrheaTotal++ }
    summary.valid++
  }
  for (const row of [...groups.values()].sort((a, b) => a.frequency - b.frequency)) {
    const n = row.diarrhea + row.nonDiarrhea
    if (n < minCount || small(row.diarrhea, minCount) || small(row.nonDiarrhea, minCount)) {
      summary.suppressed++
      summary.rows.push({ frequency: row.frequency, state: 'suppressed' })
      continue
    }
    summary.displayed += n
    summary.rows.push({ ...row, n, state: 'ready', diarrheaPercent: percent(row.diarrhea, summary.diarrheaTotal), nonDiarrheaPercent: percent(row.nonDiarrhea, summary.nonDiarrheaTotal) })
  }
  return summary
}

export function summarizeStoolShape(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = summarizeFactorStatus(records, 'stoolShape', stoolShapeCategory, minCount)
  summary.rows.sort((a, b) => b.n - a.n || a.label.localeCompare(b.label, 'id-ID'))
  return summary
}

export function clinicalCoverage(summary) {
  const excluded = summary.missingFactor + summary.invalidFactor + summary.missingStatus + summary.invalidStatus
  return `${formatStatusCount(summary.displayed)} catatan ditampilkan.${excluded ? ` ${formatStatusCount(excluded)} catatan kosong atau tidak valid.` : ''}${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
}

export function stoolFrequencyInsight(summary) {
  const rows = summary.rows.filter(row => row.state === 'ready')
  if (!rows.length) return 'Belum ada frekuensi BAB yang dapat ditampilkan.'
  const overlap = rows.filter(row => row.diarrhea > 0 && row.nonDiarrhea > 0)
  if (overlap.length) return `Kedua status sama-sama tercatat pada ${formatStatusCount(overlap.length)} nilai frekuensi BAB yang ditampilkan.`
  return 'Tidak ditemukan nilai frekuensi BAB yang memuat kedua status pada kelompok yang ditampilkan.'
}

export function stoolShapeInsight(summary) {
  if (!summary.rows.length) return 'Belum ada kategori bentuk feses yang dapat ditampilkan.'
  if (summary.rows.length === 1) {
    const row = summary.rows[0]
    return `Pada kategori ${row.label}, ${formatStatusPercent(row.diarrheaPercent)} catatan berstatus Diare.`
  }
  const max = Math.max(...summary.rows.map(row => row.diarrheaPercent))
  const winners = summary.rows.filter(row => Math.abs(row.diarrheaPercent - max) < 1e-9)
  if (winners.length > 1) return 'Beberapa bentuk feses memiliki proporsi catatan Diare tertinggi yang sama.'
  return `Kategori ${winners[0].label} memiliki proporsi catatan Diare tertinggi di antara kategori yang tampil (${formatStatusPercent(max)}).`
}
