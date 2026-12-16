import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount as count, formatStatusPercent as pct, summarizeStatusDistribution } from './statusDistribution.js'
import { summarizeFoodStatus } from './nutritionDistribution.js'
import { summarizeMealFrequency, summarizeWaterSource, summarizeCookedWater } from './familyHealthDistribution.js'
import { summarizeHandwashing, summarizeImmunization } from './hygieneDistribution.js'

// Presentation threshold, not a clinical/statistical significance threshold.
// Keep the existing provisional privacy rules separate from this rule.
export const REPORT_COMPARE_MIN = 20
export const REPORT_FACTOR_NOTE = 'Perbandingan utama hanya mencakup kategori dengan sedikitnya 20 status valid per kategori, yang lolos aturan tampilan. Selisih dihitung dari proporsi tertinggi dan terendah dalam faktor yang sama; hasil belum disesuaikan terhadap umur, wilayah, atau faktor lain.'
const round = value => Math.round(value * 10) / 10
const small = (n, min) => n > 0 && n < min
const fmt = new Intl.NumberFormat('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
export const formatReportGap = value => value === null ? 'N/A' : `${fmt.format(value)} poin persentase`

function coverageText(summary, minCount) {
  const omitted = summary.total - summary.displayed
  const safe = !small(summary.displayed, minCount) && !small(omitted, minCount)
  const text = safe ? `${count(summary.displayed)} dari ${count(summary.total)} observasi ditampilkan.` : 'Sebagian catatan tidak ditampilkan.'
  return `${text}${summary.suppressed ? ` ${count(summary.suppressed)} kategori disembunyikan.` : ''}`
}

function factorSummary(key, title, summary, comparisonMin, minCount, allowCompare, fixed = false) {
  const visible = summary.rows.map(row => ({
    label: row.label, state: 'ready', n: row.n, diarrhea: row.diarrhea, nonDiarrhea: row.nonDiarrhea,
    percent: row.diarrheaPercent, eligible: row.n >= comparisonMin,
  }))
  const rows = fixed ? (summary.labels ?? ['Ya', 'Tidak']).map(label => visible.find(row => row.label === label) || {
    label, state: summary.suppressedLabels?.includes(label) ? 'suppressed' : 'empty', eligible: false,
  }) : visible.sort((a, b) => b.percent - a.percent || a.label.localeCompare(b.label, 'id-ID'))
  const eligible = visible.filter(row => row.eligible).sort((a, b) => b.percent - a.percent || a.label.localeCompare(b.label, 'id-ID'))
  const high = eligible[0], low = eligible.at(-1)
  const comparable = allowCompare && eligible.length >= 2 && eligible.some(row => row.diarrhea > 0) && eligible.some(row => row.nonDiarrhea > 0)
  const range = comparable ? {
    high, low, gap: round(high.percent - low.percent),
    highLabels: eligible.filter(row => round(row.percent) === round(high.percent)).map(row => row.label),
    lowLabels: eligible.filter(row => round(row.percent) === round(low.percent)).map(row => row.label),
  } : null
  return { key, title, rows, range, coverage: coverageText(summary, minCount),
    note: key === 'vaccine' ? 'Setiap jawaban imunisasi dihitung terpisah sesuai label sumber.' : '',
  }
}

export function summarizeReportEvidence(records, minCount = MIN_AGGREGATE_COUNT) {
  const comparisonMin = Math.max(REPORT_COMPARE_MIN, minCount)
  const status = summarizeStatusDistribution(records)
  // A contrast is meaningful only when the scope has both recorded statuses.
  // Do not create a headline from a status group hidden by the existing threshold.
  const allowCompare = status.categories.every(row => row.count >= minCount && row.count > 0)
  const specs = [
    ['food', 'Jenis makanan', summarizeFoodStatus(records, 'original', minCount), false],
    ['meals', 'Frekuensi makan', summarizeMealFrequency(records, minCount), false],
    ['source', 'Sumber air', summarizeWaterSource(records, minCount), false],
    ['water', 'Air dimasak', summarizeCookedWater(records, minCount), true],
    ['hands', 'Cuci tangan', summarizeHandwashing(records, minCount), true],
    ['vaccine', 'Imunisasi rotavirus', summarizeImmunization(records, minCount), true],
  ]
  const factors = specs.map(([key, title, summary, fixed]) => factorSummary(key, title, summary, comparisonMin, minCount, allowCompare, fixed))
  const ranked = factors.filter(factor => factor.range !== null).sort((a, b) => b.range.gap - a.range.gap || a.title.localeCompare(b.title, 'id-ID'))
  const strongest = ranked.length ? ranked.filter(factor => factor.range.gap === ranked[0].range.gap && factor.range.gap > 0) : []
  // Do not conflate the highest category rate with the largest within-factor gap.
  const candidates = allowCompare ? factors.flatMap(factor => factor.rows.filter(row => row.eligible && row.state === 'ready').map(row => ({ ...row, factor: factor.title, factorKey: factor.key }))) : []
  const maxRate = candidates.length ? Math.max(...candidates.map(row => round(row.percent))) : null
  const highest = candidates.filter(row => round(row.percent) === maxRate)
  const factorTitle = strongest.map(factor => factor.title).join(', ')
  const conclusion = strongest.length
    ? `Perbedaan proporsi Diare terbesar yang teramati terdapat pada ${factorTitle} (${formatReportGap(strongest[0].range.gap)}). Ini merupakan prioritas untuk ditelaah lebih lanjut, bukan bukti bahwa faktor tersebut menyebabkan diare.`
    : ranked.length ? 'Tidak terdapat perbedaan proporsi yang terlihat pada ketelitian satu desimal di antara kategori yang memenuhi syarat perbandingan.'
      : 'Belum tersedia dua kategori yang cukup untuk membandingkan proporsi Diare pada faktor gizi dan kesehatan keluarga.'
  return { factors, rankedKeys: ranked.map(factor => factor.key), strongest, highest, maxRate, comparisonMin, conclusion }
}

export function reportHighestText(evidence) {
  if (!evidence.highest.length) return 'Belum ada kategori yang memenuhi syarat sorotan.'
  if (evidence.highest.length > 1) return `${count(evidence.highest.length)} kategori memiliki proporsi tertinggi yang sama pada ketelitian satu desimal (${pct(evidence.maxRate)}). Rinciannya tersedia pada rekap faktor.`
  const row = evidence.highest[0]
  return `${row.factor}: ${row.label} — ${count(row.diarrhea)} dari ${count(row.n)} catatan berstatus Diare (${pct(row.percent)}).`
}
