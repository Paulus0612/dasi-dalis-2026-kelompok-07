import { normalizeDiarrheaStatus } from './analyticsFilters.js'

const countFormatter = new Intl.NumberFormat('id-ID')
const percentFormatter = new Intl.NumberFormat('id-ID', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

export function formatStatusCount(value) {
  return countFormatter.format(value)
}

export function formatStatusPercent(value) {
  return value === null ? 'N/A' : `${percentFormatter.format(value)}%`
}

// Satu record hasil cleaning adalah satu observasi, bukan satu anak unik.
// Gunakan scopedRecords agar kedua status mempunyai penyebut yang sama.
export function summarizeStatusDistribution(records) {
  let diarrhea = 0
  let nonDiarrhea = 0
  let missing = 0
  let invalid = 0

  for (const record of records) {
    const raw = String(record.diarrheaStatus ?? '').trim()
    const status = normalizeDiarrheaStatus(raw)
    if (status === 'Diare') diarrhea += 1
    else if (status === 'Tidak Diare') nonDiarrhea += 1
    else if (!raw) missing += 1
    else invalid += 1
  }

  const valid = diarrhea + nonDiarrhea
  const percentage = (count) => valid === 0 ? null : 100 * count / valid
  return {
    total: records.length,
    valid,
    missing,
    invalid,
    categories: [
      { label: 'Diare', key: 'diarrhea', count: diarrhea, percent: percentage(diarrhea) },
      { label: 'Tidak Diare', key: 'non-diarrhea', count: nonDiarrhea, percent: percentage(nonDiarrhea) },
    ],
  }
}

// Skala jumlah bersama, dimulai dari nol, dengan interval bilangan bulat.
export function getStatusCountScale(categories) {
  const maximum = Math.max(1, ...categories.map(({ count }) => count))
  const roughStep = Math.max(1, maximum / 4)
  const magnitude = 10 ** Math.floor(Math.log10(roughStep))
  const step = [1, 2, 5, 10].map((factor) => factor * magnitude)
    .find((candidate) => candidate >= roughStep)
  const max = Math.ceil(maximum / step) * step
  const ticks = Array.from({ length: max / step + 1 }, (_, index) => index * step)
  return { max, ticks }
}

export function getStatusDistributionInsight(summary) {
  const [diarrhea, nonDiarrhea] = summary.categories
  if (!summary.valid) return 'Belum ada status valid untuk dibandingkan pada cakupan filter ini.'
  if (!diarrhea.count || !nonDiarrhea.count) {
    const present = diarrhea.count ? diarrhea : nonDiarrhea
    return `Seluruh catatan berstatus valid pada cakupan ini memiliki label ${present.label}. Perbandingan karakteristik kedua kelompok belum dapat dilakukan karena satu kategori tidak memiliki catatan.`
  }
  if (diarrhea.count === nonDiarrhea.count) {
    return 'Kedua status memiliki jumlah catatan yang sama pada cakupan ini. Analisis selanjutnya dapat membandingkan karakteristik masing-masing kelompok tanpa perbedaan ukuran kelompok pada ringkasan ini.'
  }
  const larger = diarrhea.count > nonDiarrhea.count ? diarrhea : nonDiarrhea
  const smaller = larger === diarrhea ? nonDiarrhea : diarrhea
  return `Catatan berstatus ${larger.label} lebih banyak daripada ${smaller.label}. Perbedaan jumlah ini perlu diperhatikan ketika membandingkan karakteristik kedua kelompok pada analisis selanjutnya.`
}
