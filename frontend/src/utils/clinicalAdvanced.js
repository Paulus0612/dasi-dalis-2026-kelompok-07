import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { stoolFrequencyCategory, stoolShapeCategory } from './clinicalDistribution.js'
import { quantile } from './anthropometry.js'
import { formatStatusCount } from './statusDistribution.js'

const clean = value => String(value ?? '').trim()
const small = (count, min) => count > 0 && count < min
const fmt = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 })
const statuses = ['Diare', 'Tidak Diare']

function validStatus(record, summary) {
  const raw = clean(record.diarrheaStatus)
  const status = normalizeDiarrheaStatus(raw)
  if (!status) summary[raw ? 'invalidStatus' : 'missingStatus']++
  return status
}

// Discrete frequency values, not arbitrary bins. Each cell counts D + T.
export function summarizeStoolMatrix(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, valid: 0, displayed: 0, missingFactor: 0, invalidFactor: 0, missingStatus: 0, invalidStatus: 0, suppressed: 0, shapes: [], frequencies: [], cells: [] }
  const groups = new Map(), shapes = new Set(), frequencies = new Set()
  for (const record of records) {
    const shapeRaw = clean(record.stoolShape), frequencyRaw = clean(record.stoolFrequency)
    if (!shapeRaw || !frequencyRaw) { summary.missingFactor++; continue }
    const shape = stoolShapeCategory(shapeRaw), frequency = stoolFrequencyCategory(frequencyRaw)
    if (!shape || frequency === null) { summary.invalidFactor++; continue }
    const status = validStatus(record, summary)
    if (!status) continue
    shapes.add(shape); frequencies.add(Number(frequency))
    const key = JSON.stringify([shape, Number(frequency)])
    if (!groups.has(key)) groups.set(key, { diarrhea: 0, nonDiarrhea: 0 })
    groups.get(key)[status === 'Diare' ? 'diarrhea' : 'nonDiarrhea']++
    summary.valid++
  }
  summary.shapes = [...shapes].sort((a, b) => a.localeCompare(b, 'id-ID'))
  summary.frequencies = [...frequencies].sort((a, b) => a - b)
  summary.cells = summary.shapes.flatMap(shape => summary.frequencies.map(frequency => {
    const key = JSON.stringify([shape, frequency])
    const { diarrhea, nonDiarrhea } = groups.get(key) || { diarrhea: 0, nonDiarrhea: 0 }
    const n = diarrhea + nonDiarrhea
    if (n && (n < minCount || small(diarrhea, minCount) || small(nonDiarrhea, minCount))) {
      summary.suppressed++
      return { key, shape, frequency, state: 'suppressed' }
    }
    summary.displayed += n
    return { key, shape, frequency, state: n ? 'ready' : 'empty', n, diarrhea, nonDiarrhea }
  }))
  return summary
}

export function stoolMatrixInsight(summary) {
  const rows = summary.cells.filter(row => row.state === 'ready')
  if (!rows.length) return 'Belum ada kombinasi yang dapat ditampilkan.'
  const max = Math.max(...rows.map(row => row.n))
  const winners = rows.filter(row => row.n === max)
  if (winners.length > 1) return `Beberapa kombinasi sama-sama memiliki jumlah catatan terbanyak (${formatStatusCount(max)}).`
  return `Bentuk feses ${winners[0].shape} dengan BAB ${winners[0].frequency} kali merupakan kombinasi yang paling banyak tercatat (${formatStatusCount(max)} observasi) di antara sel yang tampil.`
}

// Only technical numeric validity; no clinical threshold or unit conversion.
export function temperatureValue(value) {
  const raw = clean(value)
  if (!/^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$/.test(raw)) return null
  const numeric = Number(raw)
  return Number.isFinite(numeric) ? numeric : null
}

export function summarizeTemperature(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, valid: 0, displayed: 0, missing: 0, invalid: 0, missingStatus: 0, invalidStatus: 0, suppressed: 0, rows: [] }
  const groups = new Map(statuses.map(status => [status, []]))
  for (const record of records) {
    const raw = clean(record.temperature)
    if (!raw) { summary.missing++; continue }
    const value = temperatureValue(raw)
    if (value === null) { summary.invalid++; continue }
    const status = validStatus(record, summary)
    if (!status) continue
    groups.get(status).push(value)
    summary.valid++
  }
  for (const [status, values] of groups) {
    if (!values.length) continue
    if (values.length < minCount) { summary.suppressed++; continue }
    const sorted = [...values].sort((a, b) => a - b)
    const q1 = quantile(sorted, .25), median = quantile(sorted, .5), q3 = quantile(sorted, .75)
    const iqr = q3 - q1
    const inliers = sorted.filter(v => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr)
    summary.rows.push({ status, n: sorted.length, q1, median, q3, low: inliers[0], high: inliers.at(-1), flagged: sorted.length - inliers.length })
    summary.displayed += sorted.length
  }
  return summary
}

export function temperatureInsight(rows) {
  if (!rows.length) return 'Belum ada kelompok suhu yang dapat ditampilkan.'
  if (rows.length === 1) return `Median suhu yang tercatat pada kelompok ${rows[0].status} adalah ${fmt.format(rows[0].median)}.`
  const gap = rows[0].median - rows[1].median
  if (Math.abs(gap) < .005) return 'Median suhu yang tercatat pada kedua status hampir sama.'
  return `Median suhu yang tercatat lebih tinggi pada kelompok ${gap > 0 ? rows[0].status : rows[1].status} (selisih ${fmt.format(Math.abs(gap))}).`
}

export function temperatureCoverage(summary) {
  return `${formatStatusCount(summary.displayed)} dari ${formatStatusCount(summary.total)} catatan ditampilkan. Suhu kosong: ${formatStatusCount(summary.missing)}; tidak valid: ${formatStatusCount(summary.invalid)}. Status kosong: ${formatStatusCount(summary.missingStatus)}; tidak valid: ${formatStatusCount(summary.invalidStatus)}.${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
}
