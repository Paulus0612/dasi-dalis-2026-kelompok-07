import { DEFAULT_ANALYTICS_FILTERS, locationLabel } from './analyticsFilters.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { summarizeStatusDistribution, formatStatusCount as count, formatStatusPercent as pct } from './statusDistribution.js'
import { diagnosisDatePrecision } from './diagnosisTrend.js'
import { summarizeAgeStatus, getLargestGroupInsight } from './profileDistribution.js'
import { summarizeFoodHeatmap, foodHeatmapInsight, summarizeBoxPlot, boxPlotInsight } from './nutritionDistribution.js'
import { summarizeColumnCompleteness, columnCompletenessInsight } from './recordQuality.js'
import { summarizeStoolMatrix, stoolMatrixInsight, summarizeTemperature, temperatureInsight } from './clinicalAdvanced.js'
import { summarizeDistrictRanking, getDistrictInsight } from './districtRanking.js'
import { summarizeHygieneCombinations, hygieneCombinationInsight } from './hygieneDistribution.js'
import { summarizeDiagnosisTrend, diagnosisTrendInsight } from './diagnosisTrend.js'
import { summarizeReportEvidence, reportHighestText, formatReportGap, REPORT_FACTOR_NOTE } from './reportEvidence.js'

export const REPORT_SOURCE = 'Data warehouse Kelompok 07'
export const REPORT_NOTE = 'Ringkasan deskriptif untuk penggunaan internal; bukan estimasi prevalensi, risiko populasi, atau hubungan sebab-akibat. Kelompok kecil dapat disembunyikan. Publikasi memerlukan peninjauan privasi tersendiri.'
const small = (n, min) => n > 0 && n < min
const share = (n, total) => total ? 100 * n / total : null

export function reportScope(filters = DEFAULT_ANALYTICS_FILTERS) {
  const f = { ...DEFAULT_ANALYTICS_FILTERS, ...filters }
  return [
    { label: 'Kabupaten', value: locationLabel(f.county) },
    { label: 'Kecamatan', value: locationLabel(f.district) },
    { label: 'Periode diagnosis', value: f.period },
    { label: 'Kelompok umur', value: f.ageGroup },
    { label: 'Jenis kelamin', value: ({ L: 'Laki-laki', P: 'Perempuan' })[f.sex] || f.sex },
    // Do not echo arbitrary free-text searches into downloadable reports.
    { label: 'Pencarian wilayah', value: f.search.trim() ? 'Aktif' : 'Tidak aktif' },
  ]
}

// This is an internal report over the existing filtered records, not a new data pipeline.
export function summarizeReport(records, columns, minCount = MIN_AGGREGATE_COUNT) {
  const total = records.length
  if (!total || total < minCount) return { state: total ? 'suppressed' : 'empty', metrics: [], findings: [] }
  const status = summarizeStatusDistribution(records)
  const statusHidden = [status.valid, status.missing, status.invalid, ...status.categories.map(row => row.count)].some(n => small(n, minCount))
  const complete = records.filter(record => diagnosisDatePrecision(record.diagnosisDate).precision === 'complete').length
  const dateHidden = [complete, total - complete].some(n => small(n, minCount))
  const metrics = [
    { key: 'total', label: 'Total observasi', value: count(total), numerator: total, denominator: total, detail: 'Catatan pada cakupan filter aktif.' },
    ...status.categories.map(row => ({ key: row.key, label: `Proporsi ${row.label}`, value: statusHidden ? 'Disembunyikan' : pct(row.percent), numerator: statusHidden || !status.valid ? null : row.count, denominator: statusHidden || !status.valid ? null : status.valid, detail: statusHidden ? 'Kelompok kecil; angka tidak ditampilkan.' : status.valid ? `${count(row.count)} dari ${count(status.valid)} status valid.` : 'Tidak ada status valid.' })),
    { key: 'date', label: 'Tanggal lengkap', value: dateHidden ? 'Disembunyikan' : pct(share(complete, total)), numerator: dateHidden ? null : complete, denominator: dateHidden ? null : total, detail: dateHidden ? 'Kelompok kecil; angka tidak ditampilkan.' : `${count(complete)} dari ${count(total)} observasi.` },
  ]
  const age = summarizeAgeStatus(records).rows.filter(row => row.n >= minCount && !small(row.diarrhea, minCount) && !small(row.nonDiarrhea, minCount))
  const evidence = summarizeReportEvidence(records, minCount)
  const findings = [
    { title: 'Profil & Wilayah', text: getLargestGroupInsight(age, 'umur'), detail: getDistrictInsight(summarizeDistrictRanking(records, minCount)) },
    { title: 'Antropometri & Pola Makan', text: foodHeatmapInsight(summarizeFoodHeatmap(records, minCount)), detail: `Berat badan: ${boxPlotInsight(summarizeBoxPlot(records, 'weightKg', minCount).rows, 'kg')} Tinggi badan: ${boxPlotInsight(summarizeBoxPlot(records, 'heightCm', minCount).rows, 'cm')}` },
    { title: 'Air, Higiene & Imunisasi', text: hygieneCombinationInsight(summarizeHygieneCombinations(records, minCount)), detail: 'Perbandingan masing-masing faktor tersedia pada rekap. Imunisasi menggunakan kategori Ya dan Tidak.' },
    { title: 'Gejala & Pemeriksaan', text: stoolMatrixInsight(summarizeStoolMatrix(records, minCount)), detail: `${temperatureInsight(summarizeTemperature(records, minCount).rows)} Gejala bukan bukti faktor penyebab sebelum kejadian.` },
    { title: 'Waktu & Kualitas Pencatatan', text: diagnosisTrendInsight(summarizeDiagnosisTrend(records, minCount).rows), detail: columnCompletenessInsight(summarizeColumnCompleteness(records, columns, minCount)) },
  ]
  return { state: 'ready', metrics, findings, evidence }
}

// Quote every field, escape embedded quotes and protect against spreadsheet formulas.
function csvCell(value) {
  let text = String(value ?? '')
  if (/^[\s\uFEFF]*[=+@-]|^[\t\r\n]/.test(text)) text = `'${text}`
  return `"${text.replaceAll('"', '""')}"`
}

export function buildDatasetCsv(records, columns) {
  const fields = Object.values(columns)
  const rows = [Object.keys(columns), ...records.map(record => fields.map(field => record[field]))]
  return '\uFEFF' + rows.map(row => row.map(csvCell).join(',')).join('\r\n')
}

export function buildReportCsv(summary, scope, generatedDate) {
  if (summary.state !== 'ready') return ''
  const rows = [
    ['Bagian', 'Indikator', 'Nilai', 'Pembilang', 'Penyebut', 'Keterangan'],
    ['Informasi', 'Sumber data', REPORT_SOURCE],
    ['Informasi', 'Tanggal laporan', generatedDate],
    ...scope.map(({ label, value }) => ['Cakupan', label, value]),
    ...summary.metrics.map(({ label, value, numerator, denominator, detail }) => ['Ringkasan', label, value, numerator, denominator, detail]),
    ['Sorotan', 'Faktor dengan selisih terbesar', summary.evidence.conclusion],
    ['Sorotan', 'Kategori dengan proporsi tertinggi', reportHighestText(summary.evidence)],
    ...summary.evidence.factors.flatMap(factor => [
      ['Rekap faktor', factor.title, factor.range ? formatReportGap(factor.range.gap) : 'N/A', '', '', `${factor.coverage} ${factor.note}`.trim()],
      ...factor.rows.map(row => ['Kategori faktor', `${factor.title}: ${row.label}`, row.state === 'ready' ? pct(row.percent) : row.state === 'suppressed' ? 'Disembunyikan' : 'N/A', row.diarrhea, row.n, row.state === 'ready' ? `${count(row.nonDiarrhea)} Tidak Diare; ${row.eligible ? 'Memenuhi' : 'Belum memenuhi'} batas kategori untuk sorotan.` : '']),
    ]),
    ...summary.findings.map(({ title, text, detail }) => ['Temuan utama', title, text, '', '', detail]),
    ['Kesimpulan', 'Interpretasi hasil', summary.evidence.conclusion],
    ['Interpretasi', 'Perbandingan faktor', REPORT_FACTOR_NOTE],
    ['Interpretasi', 'Penggunaan internal', REPORT_NOTE],
  ]
  return '\uFEFF' + rows.map(row => Array.from({ length: 6 }, (_, i) => csvCell(row[i])).join(',')).join('\r\n')
}
