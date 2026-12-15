import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount } from './statusDistribution.js'

const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
const monthOnly = /^(?:0?[1-9]|1[0-2]|jan(?:uari)?|feb(?:ruari)?|mar(?:et)?|apr(?:il)?|mei|jun(?:i)?|jul(?:i)?|agu(?:stus)?|sep(?:tember)?|okt(?:ober)?|nov(?:ember)?|des(?:ember)?)$/i
const clean = value => String(value ?? '').trim()
const small = (count, min) => count > 0 && count < min

// Full-date contract from warehouse: DD/MM/YYYY.
// Never infer a year/day from a partial date.
export function diagnosisDatePrecision(value) {
  const raw = clean(value)
  if (!raw) return { precision: 'missing' }
  const match = raw.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
  if (match) {
    const [, d, m, y] = match
    const day = Number(d), month = Number(m), year = Number(y)
    const date = new Date(Date.UTC(year, month - 1, day))
    if (date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day) {
      return { precision: 'complete', key: `${y}-${m}`, index: year * 12 + month - 1 }
    }
  }
  return { precision: monthOnly.test(raw) ? 'monthOnly' : 'invalid' }
}

function monthKey(index) {
  return `${String(Math.floor(index / 12)).padStart(4, '0')}-${String(index % 12 + 1).padStart(2, '0')}`
}

export function formatDiagnosisMonth(key) {
  const [year, month] = key.split('-')
  return `${monthNames[Number(month) - 1]} ${year}`
}

export function summarizeDiagnosisTrend(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, complete: 0, monthOnly: 0, missing: 0, invalid: 0, missingStatus: 0, invalidStatus: 0, valid: 0, displayed: 0, suppressed: 0, rows: [] }
  const groups = new Map()
  let first = Infinity, last = -Infinity
  for (const record of records) {
    const date = diagnosisDatePrecision(record.diagnosisDate)
    summary[date.precision]++
    if (date.precision !== 'complete') continue
    first = Math.min(first, date.index); last = Math.max(last, date.index)
    const raw = clean(record.diarrheaStatus), status = normalizeDiarrheaStatus(raw)
    if (!status) { summary[raw ? 'invalidStatus' : 'missingStatus']++; continue }
    if (!groups.has(date.key)) groups.set(date.key, { diarrhea: 0, nonDiarrhea: 0 })
    groups.get(date.key)[status === 'Diare' ? 'diarrhea' : 'nonDiarrhea']++
    summary.valid++
  }
  for (let index = first; index <= last; index++) {
    const key = monthKey(index)
    const counts = groups.get(key)
    if (!counts) { summary.rows.push({ key, state: 'empty' }); continue }
    const n = counts.diarrhea + counts.nonDiarrhea
    if (n < minCount || small(counts.diarrhea, minCount) || small(counts.nonDiarrhea, minCount)) {
      summary.suppressed++; summary.rows.push({ key, state: 'suppressed' }); continue
    }
    summary.displayed += n
    summary.rows.push({ key, state: 'ready', n, ...counts })
  }
  return summary
}

// Separate paths across missing or suppressed months; do not bridge gaps.
export function diagnosisLineSegments(rows, key) {
  const segments = []
  let current = []
  rows.forEach((row, index) => {
    if (row.state === 'ready') current.push({ index, value: row[key] })
    else if (current.length) { segments.push(current); current = [] }
  })
  if (current.length) segments.push(current)
  return segments
}

export function diagnosisTrendInsight(rows) {
  const valid = rows.filter(row => row.state === 'ready')
  if (!valid.length) return 'Belum ada bulan dengan catatan yang dapat ditampilkan.'
  const max = Math.max(...valid.map(row => row.n))
  const winners = valid.filter(row => row.n === max)
  if (winners.length > 1) return `Beberapa bulan memiliki jumlah catatan bertanggal lengkap terbanyak yang sama (${formatStatusCount(max)} observasi).`
  return `${formatDiagnosisMonth(winners[0].key)} memiliki jumlah catatan bertanggal lengkap terbanyak (${formatStatusCount(max)} observasi) di antara bulan yang tampil.`
}

export function diagnosisTrendCoverage(summary) {
  const excluded = summary.total - summary.valid
  return `${formatStatusCount(summary.displayed)} catatan ditampilkan. Tidak tercakup: ${formatStatusCount(excluded)} (hanya bulan: ${formatStatusCount(summary.monthOnly)}; tanggal kosong: ${formatStatusCount(summary.missing)}; tanggal tidak valid: ${formatStatusCount(summary.invalid)}; status kosong: ${formatStatusCount(summary.missingStatus)}; status tidak valid: ${formatStatusCount(summary.invalidStatus)}).${summary.suppressed ? ` ${summary.suppressed} bulan disembunyikan.` : ''}`
}
