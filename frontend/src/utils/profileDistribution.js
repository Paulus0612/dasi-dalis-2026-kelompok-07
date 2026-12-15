import {
  ANALYTICS_AGE_GROUPS,
  getAnalyticsAgeGroup,
  normalizeSex,
  normalizeDiarrheaStatus,
} from './analyticsFilters.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const ratio = (part, total) => total ? 100 * part / total : null
const clean = (value) => String(value ?? '').trim()
const emptyGroup = (label) => ({ label, total: 0, diarrhea: 0, nonDiarrhea: 0, missing: 0, invalid: 0 })

// Each record is one observation. Never deduplicate by ID or infer a missing category.
function groupStatus(records, getGroup, predefined = []) {
  const groups = new Map(predefined.map((label) => [label, emptyGroup(label)]))
  for (const record of records) {
    const label = getGroup(record)
    if (!groups.has(label)) groups.set(label, emptyGroup(label))
    const group = groups.get(label)
    group.total += 1
    const raw = clean(record.diarrheaStatus)
    const status = normalizeDiarrheaStatus(raw)
    if (status === 'Diare') group.diarrhea += 1
    else if (status === 'Tidak Diare') group.nonDiarrhea += 1
    else if (!raw) group.missing += 1
    else group.invalid += 1
  }
  const rows = [...groups.values()].map((group) => {
    const n = group.diarrhea + group.nonDiarrhea
    return { ...group, n, diarrheaPercent: ratio(group.diarrhea, n), nonDiarrheaPercent: ratio(group.nonDiarrhea, n) }
  })
  const valid = rows.reduce((sum, row) => sum + row.n, 0)
  return {
    total: records.length,
    valid,
    missing: rows.reduce((sum, row) => sum + row.missing, 0),
    invalid: rows.reduce((sum, row) => sum + row.invalid, 0),
    rows: rows.map((row) => ({ ...row, share: ratio(row.n, valid) })),
  }
}

export function summarizeAgeStatus(records) {
  const result = groupStatus(records, (record) => getAnalyticsAgeGroup(record.ageMonths), ANALYTICS_AGE_GROUPS)
  return { ...result, rows: result.rows.filter((row) => row.total > 0) }
}

export function summarizeSexStatus(records) {
  const result = groupStatus(records, (record) => {
    const sex = normalizeSex(record.sex)
    if (sex === 'L') return 'Laki-laki'
    if (sex === 'P') return 'Perempuan'
    return clean(record.sex) ? 'Tidak valid' : 'Belum diketahui'
  }, ['Laki-laki', 'Perempuan', 'Belum diketahui', 'Tidak valid'])
  return { ...result, rows: result.rows.filter((row, index) => index < 2 || row.total > 0) }
}

export function summarizeCountyStatus(records) {
  const result = groupStatus(records, (record) => clean(record.county) || 'Belum diketahui')
  return {
    ...result,
    rows: result.rows.sort((a, b) => b.n - a.n || a.label.localeCompare(b.label, 'id-ID')),
  }
}

export function getProfileCoverage(summary) {
  return `n = ${formatStatusCount(summary.valid)} status valid dari ${formatStatusCount(summary.total)} observasi terfilter. Status kosong: ${formatStatusCount(summary.missing)}; tidak valid: ${formatStatusCount(summary.invalid)}.`
}

export function getLargestGroupInsight(rows, kind) {
  const excluded = ['Tidak diketahui', 'Belum diketahui', 'Tidak valid']
  const known = rows.filter((row) => row.n > 0 && !excluded.includes(row.label))
  if (!known.length) return `Belum ada kelompok ${kind} dengan status valid dan kategori yang diketahui.`
  const max = Math.max(...known.map((row) => row.n))
  const winners = known.filter((row) => row.n === max)
  if (known.length === 1) return `Catatan dengan ${kind} yang diketahui dan status valid hanya terdapat pada kelompok ${winners[0].label}.`
  if (winners.length > 1) return `${formatStatusCount(winners.length)} kelompok ${kind} memiliki jumlah catatan valid tertinggi yang sama (${formatStatusCount(max)} per kelompok).`
  return `Kelompok ${winners[0].label} memiliki catatan berstatus valid terbanyak (${formatStatusCount(max)} observasi).`
}

export function getSexInsight(summary) {
  const [male, female] = summary.rows
  if (!male?.n || !female?.n) return 'Perbandingan laki-laki dan perempuan belum dapat dilakukan karena tidak semua kelompok memiliki status valid.'
  const comparison = male.diarrhea * female.n - female.diarrhea * male.n
  if (comparison === 0) return 'Proporsi catatan berstatus Diare sama pada laki-laki dan perempuan.'
  const higher = comparison > 0 ? male : female
  const lower = comparison > 0 ? female : male
  const gap = higher.diarrheaPercent - lower.diarrheaPercent
  if (gap < 0.1 || formatStatusPercent(higher.diarrheaPercent) === formatStatusPercent(lower.diarrheaPercent)) {
    return 'Proporsi catatan berstatus Diare pada laki-laki dan perempuan hampir sama.'
  }
  return `Proporsi Diare pada ${higher.label.toLocaleLowerCase('id-ID')} lebih tinggi dengan selisih ${gap.toLocaleString('id-ID', { maximumFractionDigits: 1 })} poin persentase.`
}
