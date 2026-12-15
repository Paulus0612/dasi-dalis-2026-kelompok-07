import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { diagnosisDatePrecision } from './diagnosisTrend.js'
import { summarizeCookedWater } from './familyHealthDistribution.js'
import { summarizeHandwashing, summarizeImmunization, HYGIENE_OPTIONS } from './hygieneDistribution.js'
import { formatStatusPercent as pct } from './statusDistribution.js'

export const DATE_PRECISIONS = Object.freeze([
  { key: 'complete', label: 'Lengkap', color: '#537fba' },
  { key: 'monthOnly', label: 'Hanya bulan', color: '#e5b454' },
  { key: 'missing', label: 'Kosong', color: '#cbd5e1' },
  { key: 'invalid', label: 'Tidak valid', color: '#a78bda' },
])
const statuses = ['Diare', 'Tidak Diare']
const small = (n, min) => n > 0 && n < min
const percentage = (n, total) => total ? 100 * n / total : null
const blank = value => value == null || (typeof value === 'string' && !value.trim())

// Use exactly the same parser as the diagnosis trend (Analysis 22).
export function summarizeDateCompleteness(records, minCount = MIN_AGGREGATE_COUNT) {
  const groups = statuses.map(label => ({ label, n: 0, complete: 0, monthOnly: 0, missing: 0, invalid: 0 }))
  const summary = { total: records.length, valid: 0, missingStatus: 0, invalidStatus: 0, suppressed: 0, displayed: 0, rows: [] }
  for (const record of records) {
    const status = normalizeDiarrheaStatus(record.diarrheaStatus)
    if (!status) {
      summary[blank(record.diarrheaStatus) ? 'missingStatus' : 'invalidStatus']++
      continue
    }
    const row = groups.find(group => group.label === status)
    row.n++
    row[diagnosisDatePrecision(record.diagnosisDate).precision]++
    summary.valid++
  }
  summary.rows = groups.map(row => {
    if (!row.n) return { label: row.label, state: 'empty' }
    if (row.n < minCount || DATE_PRECISIONS.some(({ key }) => small(row[key], minCount))) {
      summary.suppressed++
      return { label: row.label, state: 'suppressed' }
    }
    summary.displayed += row.n
    return { label: row.label, n: row.n, state: 'ready', segments: DATE_PRECISIONS.map(category => ({ ...category, count: row[category.key], percent: percentage(row[category.key], row.n) })) }
  })
  return summary
}

export function dateCompletenessInsight(summary) {
  const rows = summary.rows.filter(row => row.state === 'ready')
  if (!rows.length) return 'Belum ada kelompok yang dapat ditampilkan.'
  const complete = row => row.segments.find(segment => segment.key === 'complete').percent
  if (rows.length === 1) return `${pct(complete(rows[0]))} catatan pada kelompok ${rows[0].label} memiliki tanggal diagnosis lengkap.`
  const gap = complete(rows[0]) - complete(rows[1])
  if (Math.abs(gap) < .05) return 'Proporsi tanggal diagnosis lengkap pada kedua status hampir sama.'
  return `Proporsi tanggal diagnosis lengkap lebih tinggi pada kelompok ${gap > 0 ? rows[0].label : rows[1].label} (selisih ${Math.abs(gap).toLocaleString('id-ID', { maximumFractionDigits: 1 })} poin persentase).`
}

// Columns are supplied by App.jsx's dashboard record contract.
// This is an audit of the cleaned records, not an audit of the raw workbook.
// A literal TD dot is invalid, not blank. Cleaning may already have converted it to blank.
export function summarizeColumnCompleteness(records, columns, minCount = MIN_AGGREGATE_COUNT) {
  const total = records.length
  const rows = Object.entries(columns).map(([label, field], index) => {
    if (!total || records.some(record => !Object.hasOwn(record, field))) return { label, field, index, state: 'empty' }
    let missing = 0, invalid = 0
    for (const record of records) {
      if (blank(record[field])) missing++
      else if (field === 'bloodPressure' && String(record[field]).trim() === '.') invalid++
    }
    if (total < minCount || small(missing, minCount) || small(total - missing, minCount) || small(invalid, minCount) || small(total - missing - invalid, minCount)) {
      return { label, field, index, state: 'suppressed' }
    }
    return { label, field, index, state: 'ready', missing, n: total, percent: percentage(missing, total), ...(field === 'bloodPressure' ? { invalid } : {}) }
  })
  // Hidden counts are not used for ranking, including their position.
  rows.sort((a, b) => Number(b.state === 'ready') - Number(a.state === 'ready') || (b.percent ?? 0) - (a.percent ?? 0) || a.index - b.index)
  return { total, rows, displayed: rows.filter(row => row.state === 'ready').length, suppressed: rows.filter(row => row.state === 'suppressed').length, unavailable: rows.filter(row => row.state === 'empty').length }
}

export function columnCompletenessInsight(summary) {
  const rows = summary.rows.filter(row => row.state === 'ready')
  if (!rows.length) return 'Belum ada kolom yang dapat ditampilkan pada cakupan ini.'
  const max = Math.max(...rows.map(row => row.missing))
  if (!max) return 'Tidak ditemukan nilai kosong pada kolom yang dapat ditampilkan.'
  const winners = rows.filter(row => row.missing === max)
  if (winners.length > 1) return `${winners.length} kolom memiliki tingkat kekosongan tertinggi yang sama (${pct(winners[0].percent)}) di antara kolom yang tampil.`
  return `${winners[0].label} memiliki tingkat kekosongan tertinggi di antara kolom yang tampil (${pct(winners[0].percent)}).`
}

// Each factor has its own valid denominator. Reuse the existing factor summaries.
// Per the latest UI decision, immunization is limited to Ya/Tidak without merging source labels.
export function summarizeFamilyComparison(records, minCount = MIN_AGGREGATE_COUNT) {
  const factors = [
    { key: 'water', title: 'Air dimasak', summary: summarizeCookedWater(records, minCount) },
    { key: 'hands', title: 'Cuci tangan', summary: summarizeHandwashing(records, minCount) },
    { key: 'vaccine', title: 'Imunisasi rotavirus', summary: summarizeImmunization(records, minCount) },
  ]
  return factors.map(({ key, title, summary }) => ({
    key, title, total: records.length, valid: summary.valid, displayed: summary.displayed,
    missingFactor: summary.missingFactor, invalidFactor: summary.invalidFactor,
    missingStatus: summary.missingStatus, invalidStatus: summary.invalidStatus,
    excludedCategory: summary.excludedCategory ?? 0,
    suppressed: summary.suppressed,
    rows: HYGIENE_OPTIONS.map(label => {
      const row = summary.rows.find(item => item.label === label)
      return row ? { label, state: 'ready', n: row.n, diarrhea: row.diarrhea, nonDiarrhea: row.nonDiarrhea, percent: row.diarrheaPercent }
        : { label, state: summary.suppressedLabels.includes(label) ? 'suppressed' : 'empty' }
    }),
  }))
}

export function familyComparisonInsight(factors) {
  const rows = factors.flatMap(factor => factor.rows.filter(row => row.state === 'ready').map(row => ({ ...row, title: factor.title })))
  if (!rows.length) return 'Belum ada kategori yang dapat ditampilkan.'
  const max = Math.max(...rows.map(row => row.percent))
  const winners = rows.filter(row => Math.abs(row.percent - max) < 1e-9)
  if (winners.length > 1) return 'Beberapa kategori memiliki proporsi catatan Diare tertinggi yang sama; hasil bersifat deskriptif.'
  return `Proporsi catatan Diare tertinggi di antara kategori yang tampil terdapat pada ${winners[0].title.toLocaleLowerCase('id-ID')}: ${winners[0].label} (${pct(max)}). Hasil bukan ukuran risiko.`
}
