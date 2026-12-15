import { ANALYTICS_AGE_GROUPS, getAnalyticsAgeGroup, normalizeDiarrheaStatus } from './analyticsFilters.js'
import { ANTHROPOMETRY_FIELDS, quantile } from './anthropometry.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const clean = (value) => String(value ?? '').trim()
const pct = (part, total) => total ? part / total * 100 : null
const small = (n, min) => n > 0 && n < min
const ages = ANALYTICS_AGE_GROUPS.slice(0, 7)
const validAge = (age) => ages.includes(age)
const fmt = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 })
export const FOOD_CATEGORY_MODES = Object.freeze(['original', 'normalized'])

// Only normalize spelling/case/spacing, never infer or merge dietary meanings.
// The input remains the cleaned record, not the original workbook.
export function foodCategory(value, mode = 'original') {
  if (!FOOD_CATEGORY_MODES.includes(mode)) throw new Error('Mode kategori makanan tidak dikenali')
  const text = clean(value)
  return mode === 'normalized' ? text.normalize('NFC').replace(/\s+/g, ' ').toLocaleLowerCase('id-ID') : text
}

export function summarizeBoxPlot(records, field, minCount = MIN_AGGREGATE_COUNT) {
  if (!Object.hasOwn(ANTHROPOMETRY_FIELDS, field)) throw new Error('Indikator antropometri tidak dikenali')
  const groups = new Map()
  const result = { total: records.length, missing: 0, invalid: 0, unknownAge: 0, unknownStatus: 0, suppressed: 0, displayed: 0, rows: [] }
  for (const record of records) {
    const raw = clean(record[field]); const value = Number(raw)
    if (!raw) { result.missing++; continue }
    if (!Number.isFinite(value) || value <= 0) { result.invalid++; continue }
    const age = getAnalyticsAgeGroup(record.ageMonths)
    if (!validAge(age)) { result.unknownAge++; continue }
    const status = normalizeDiarrheaStatus(record.diarrheaStatus)
    if (!status) { result.unknownStatus++; continue }
    const key = `${age}|${status}`
    if (!groups.has(key)) groups.set(key, { key, age, status, values: [] })
    groups.get(key).values.push(value)
  }
  for (const { key, age, status, values } of groups.values()) {
    if (values.length < minCount) { result.suppressed++; continue }
    const sorted = [...values].sort((a, b) => a - b)
    const q1 = quantile(sorted, .25), median = quantile(sorted, .5), q3 = quantile(sorted, .75)
    const iqr = q3 - q1
    const inside = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr)
    // Whiskers end at observed values, not the theoretical fences.
    // Outliers are counted, never removed from the original sample or quartiles.
    result.rows.push({ key, age, status, n: sorted.length, q1, median, q3,
      low: inside[0] ?? median, high: inside.at(-1) ?? median, flagged: sorted.length - inside.length })
    result.displayed += sorted.length
  }
  result.rows.sort((a, b) => ages.indexOf(a.age) - ages.indexOf(b.age) || a.status.localeCompare(b.status))
  return result
}

export function boxPlotInsight(rows, unit) {
  const comparisons = ages.map((age) => ({ age, d: rows.find((r) => r.age === age && r.status === 'Diare'), t: rows.find((r) => r.age === age && r.status === 'Tidak Diare') })).filter(({ d, t }) => d && t)
  if (!comparisons.length) return 'Belum ada kelompok umur dengan kedua status yang dapat dibandingkan.'
  const max = Math.max(...comparisons.map(({ d, t }) => Math.abs(d.median - t.median)))
  if (!max) return 'Median kedua status sama pada seluruh kelompok umur yang dapat dibandingkan.'
  const tied = comparisons.filter(({ d, t }) => Math.abs(Math.abs(d.median - t.median) - max) < 1e-9)
  if (tied.length > 1) return `Beberapa kelompok umur memiliki selisih median terbesar yang sama (${fmt.format(max)} ${unit}).`
  return `Selisih median terbesar terlihat pada umur ${tied[0].age.replace(' (perlu konfirmasi)', '')} (${fmt.format(max)} ${unit}).`
}

export function summarizeFoodHeatmap(records, minCount = MIN_AGGREGATE_COUNT) {
  const groups = new Map(), categories = new Set()
  const result = { total: records.length, missingFood: 0, unknownAge: 0, valid: 0, suppressed: 0, rows: [], categories: [] }
  for (const record of records) {
    const food = foodCategory(record.foodType)
    if (!food) { result.missingFood++; continue }
    const age = getAnalyticsAgeGroup(record.ageMonths)
    if (!validAge(age)) { result.unknownAge++; continue }
    if (!groups.has(age)) groups.set(age, new Map())
    const group = groups.get(age)
    group.set(food, (group.get(food) || 0) + 1)
    categories.add(food); result.valid++
  }
  result.categories = [...categories].sort((a, b) => a.localeCompare(b, 'id-ID'))
  for (const age of ages) {
    const group = groups.get(age)
    if (!group) continue
    const n = [...group.values()].reduce((sum, v) => sum + v, 0)
    // Complementary hiding: if a single nonzero cell is small, also hide one
    // other nonzero cell. This is provisional, not protection against differencing.
    const hidden = new Set(result.categories.filter((food) => n < minCount || small(group.get(food) || 0, minCount)))
    if (hidden.size === 1) {
      const other = result.categories.find((food) => !hidden.has(food) && (group.get(food) || 0) > 0)
      if (other) hidden.add(other)
    }
    const cells = result.categories.map((food) => {
      const count = group.get(food) || 0
      if (hidden.has(food)) { result.suppressed++; return { food, hidden: true, count: null, percent: null } }
      return { food, hidden: false, count, percent: pct(count, n) }
    })
    result.rows.push({ age, n: n < minCount ? null : n, cells })
  }
  return result
}

export function foodHeatmapInsight(summary) {
  const rows = summary.rows.filter((row) => row.n !== null)
  const cells = rows.flatMap(({ age, cells }) => cells.filter((cell) => cell.percent !== null && cell.count > 0).map((cell) => ({ ...cell, age })))
  if (!cells.length) return 'Belum tersedia kelompok dengan komposisi makanan yang dapat ditampilkan lengkap.'
  const max = Math.max(...cells.map((cell) => cell.percent))
  const winners = cells.filter((cell) => cell.percent === max)
  if (winners.length > 1) return 'Beberapa kombinasi umur dan jenis makanan memiliki proporsi tertinggi yang sama.'
  const { food, age, percent } = winners[0]
  return `Pada kelompok ${age.replace(' (perlu konfirmasi)', '')}, ${food} memiliki proporsi ${formatStatusPercent(percent)}, tertinggi di antara sel yang tampil.`
}

export function summarizeFoodStatus(records, mode = 'original', minCount = MIN_AGGREGATE_COUNT) {
  const groups = new Map()
  const result = { total: records.length, missingFood: 0, missingStatus: 0, invalidStatus: 0, valid: 0, displayed: 0, suppressed: 0, rows: [] }
  for (const record of records) {
    const label = foodCategory(record.foodType, mode)
    if (!label) { result.missingFood++; continue }
    const raw = clean(record.diarrheaStatus); const status = normalizeDiarrheaStatus(raw)
    if (!status) { if (raw) result.invalidStatus++; else result.missingStatus++; continue }
    if (!groups.has(label)) groups.set(label, { label, diarrhea: 0, nonDiarrhea: 0 })
    groups.get(label)[status === 'Diare' ? 'diarrhea' : 'nonDiarrhea']++
    result.valid++
  }
  for (const row of groups.values()) {
    const n = row.diarrhea + row.nonDiarrhea
    if (n < minCount || small(row.diarrhea, minCount) || small(row.nonDiarrhea, minCount)) { result.suppressed++; continue }
    result.rows.push({ ...row, n, total: n, missing: 0, invalid: 0, share: pct(n, result.valid), diarrheaPercent: pct(row.diarrhea, n), nonDiarrheaPercent: pct(row.nonDiarrhea, n) })
    result.displayed += n
  }
  result.rows.sort((a, b) => b.n - a.n || a.label.localeCompare(b.label, 'id-ID'))
  return result
}

export function foodStatusInsight(rows) {
  if (!rows.length) return 'Belum tersedia kategori makanan yang dapat dibandingkan.'
  const max = Math.max(...rows.map((r) => r.diarrheaPercent))
  const winners = rows.filter((r) => r.diarrheaPercent === max)
  if (rows.length === 1) return `Pada kategori ${rows[0].label}, ${formatStatusCount(rows[0].diarrhea)} dari ${formatStatusCount(rows[0].n)} catatan berstatus Diare.`
  if (winners.length > 1) return 'Beberapa kategori makanan memiliki proporsi catatan Diare tertinggi yang sama.'
  return `Kategori ${winners[0].label} memiliki proporsi catatan Diare tertinggi di antara kategori yang tampil (${formatStatusPercent(max)}).`
}
