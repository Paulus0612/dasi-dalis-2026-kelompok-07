import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { cookedWaterCategory, summarizeFactorStatus } from './familyHealthDistribution.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

export const HYGIENE_OPTIONS = Object.freeze(['Ya', 'Tidak'])
const clean = (value) => String(value ?? '').trim()
const small = (count, min) => count > 0 && count < min
const percent = (count, n) => n ? 100 * count / n : null

// Preserve both questionnaires' labels. Their equivalence has not been verified.
const immunizationPairs = [['Sudah', 'Belum'], HYGIENE_OPTIONS]
const immunizationNames = new Map(immunizationPairs.flat().map(label => [label.toLowerCase(), label]))

export function immunizationCategory(value) {
  return immunizationNames.get(clean(value).toLowerCase()) ?? null
}

export function immunizationLabels(observed) {
  return immunizationPairs.filter(pair => pair.some(label => observed.has(label))).flat()
}

export function summarizeHandwashing(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = summarizeFactorStatus(records, 'handwashing', cookedWaterCategory, minCount)
  summary.slots = HYGIENE_OPTIONS.map((label) => {
    const row = summary.rows.find((item) => item.label === label)
    if (row) return { ...row, state: 'ready' }
    return { label, state: summary.suppressedLabels.includes(label) ? 'suppressed' : 'empty' }
  })
  return summary
}

export function summarizeImmunization(records, minCount = MIN_AGGREGATE_COUNT) {
  const included = records.filter((record) => !clean(record.rotavirus) || immunizationCategory(record.rotavirus))
  const summary = summarizeFactorStatus(included, 'rotavirus', immunizationCategory, minCount)
  summary.excludedCategory = records.length - included.length
  summary.total = records.length
  summary.labels = immunizationLabels(new Set([...summary.rows.map(row => row.label), ...summary.suppressedLabels]))
  summary.rows.sort((a, b) => summary.labels.indexOf(a.label) - summary.labels.indexOf(b.label))
  return summary
}

// A fixed 2x2 matrix; excluded records counted once. Never expose counts in hidden cells.
export function summarizeHygieneCombinations(records, minCount = MIN_AGGREGATE_COUNT) {
  const combinations = HYGIENE_OPTIONS.flatMap((water) => HYGIENE_OPTIONS.map((hands) => ({ water, hands, diarrhea: 0, nonDiarrhea: 0 })))
  const summary = { total: records.length, valid: 0, displayed: 0, suppressed: 0, missingFactor: 0, invalidFactor: 0, missingStatus: 0, invalidStatus: 0, cells: [] }
  for (const record of records) {
    const waterRaw = clean(record.waterCooked)
    const handsRaw = clean(record.handwashing)
    if (!waterRaw || !handsRaw) { summary.missingFactor++; continue }
    const water = cookedWaterCategory(waterRaw)
    const hands = cookedWaterCategory(handsRaw)
    if (!water || !hands) { summary.invalidFactor++; continue }
    const rawStatus = clean(record.diarrheaStatus)
    const status = normalizeDiarrheaStatus(rawStatus)
    if (!status) { if (rawStatus) summary.invalidStatus++; else summary.missingStatus++; continue }
    const cell = combinations.find((item) => item.water === water && item.hands === hands)
    cell[status === 'Diare' ? 'diarrhea' : 'nonDiarrhea']++
    summary.valid++
  }
  summary.cells = combinations.map(({ water, hands, diarrhea, nonDiarrhea }) => {
    const n = diarrhea + nonDiarrhea
    if (!n) return { water, hands, state: 'empty', n: 0, diarrhea: 0, nonDiarrhea: 0, diarrheaPercent: null }
    if (n < minCount || small(diarrhea, minCount) || small(nonDiarrhea, minCount)) {
      summary.suppressed++
      return { water, hands, state: 'suppressed' }
    }
    summary.displayed += n
    return { water, hands, state: 'ready', n, diarrhea, nonDiarrhea, diarrheaPercent: percent(diarrhea, n) }
  })
  return summary
}

// Short, visible coverage. A hidden cell is not an empty cell.
export function hygieneCoverage(summary) {
  const omitted = summary.missingFactor + summary.invalidFactor + summary.missingStatus + summary.invalidStatus
  const count = summary.suppressed ? `${formatStatusCount(summary.displayed)} catatan valid ditampilkan.` : `${formatStatusCount(summary.valid)} dari ${formatStatusCount(summary.total)} catatan dapat dianalisis.`
  return `${count}${omitted ? ` ${formatStatusCount(omitted)} catatan kosong/tidak valid.` : ''}${summary.excludedCategory ? ` ${formatStatusCount(summary.excludedCategory)} catatan kategori lain tidak disertakan.` : ''}${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
}

const gapLabel = (gap) => Math.abs(gap).toLocaleString('id-ID', { maximumFractionDigits: 1 })
export function handwashingInsight(rows) {
  const yes = rows.find((row) => row.label === 'Ya')
  const no = rows.find((row) => row.label === 'Tidak')
  if (!yes || !no) return 'Perbandingan kedua kebiasaan cuci tangan belum dapat ditampilkan secara lengkap.'
  const gap = yes.diarrheaPercent - no.diarrheaPercent
  if (Math.abs(gap) < .05) return 'Proporsi catatan Diare pada kedua kelompok hampir sama.'
  return `Proporsi catatan Diare lebih tinggi pada kelompok cuci tangan ${gap > 0 ? 'Ya' : 'Tidak'} (selisih ${gapLabel(gap)} poin persentase).`
}

export function hygieneCombinationInsight(summary) {
  // Avoid selecting a single-class cell as a comparative finding.
  const rows = summary.cells.filter((cell) => cell.state === 'ready' && cell.diarrhea > 0 && cell.nonDiarrhea > 0)
  if (rows.length < 2) return 'Belum cukup kombinasi dengan kedua status untuk membandingkan proporsi catatan Diare.'
  const max = Math.max(...rows.map((row) => row.diarrheaPercent))
  const winners = rows.filter((row) => Math.abs(row.diarrheaPercent - max) < 1e-9)
  if (winners.length > 1) return 'Beberapa kombinasi memiliki proporsi catatan Diare tertinggi yang sama.'
  const row = winners[0]
  return `Air ${row.water === 'Ya' ? 'dimasak' : 'tidak dimasak'} dan cuci tangan ${row.hands} memiliki proporsi Diare tertinggi (${formatStatusPercent(max)}) di antara kombinasi dengan kedua status.`
}

export function immunizationInsight(rows) {
  if (!rows.length) return 'Belum ada kategori imunisasi yang dapat ditampilkan.'
  if (rows.length === 1) return `Kategori imunisasi ${rows[0].label} memiliki ${formatStatusPercent(rows[0].diarrheaPercent)} catatan berstatus Diare.`
  const max = Math.max(...rows.map((row) => row.diarrheaPercent))
  const winners = rows.filter((row) => Math.abs(row.diarrheaPercent - max) < 1e-9)
  if (winners.length > 1) return 'Beberapa kategori imunisasi memiliki proporsi catatan Diare tertinggi yang sama.'
  return `Kategori imunisasi ${winners[0].label} memiliki proporsi catatan Diare tertinggi (${formatStatusPercent(max)}) di antara kategori yang tampil.`
}
