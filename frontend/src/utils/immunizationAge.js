import { ANALYTICS_AGE_GROUPS, getAnalyticsAgeGroup } from './analyticsFilters.js'
import { immunizationCategory, immunizationLabels } from './hygieneDistribution.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const ageGroups = ANALYTICS_AGE_GROUPS.slice(0, -2)
const small = (count, min) => count > 0 && count < min

// Each age group uses its own denominator regardless of diarrhea status.
export function summarizeImmunizationAge(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, valid: 0, displayed: 0, excludedCategory: 0, missingImmunization: 0, missingAge: 0, invalidAge: 0, suppressed: 0, rows: [] }
  const groups = new Map()
  const observed = new Set()
  for (const record of records) {
    if (!String(record.rotavirus ?? '').trim()) { summary.missingImmunization++; continue }
    const status = immunizationCategory(record.rotavirus)
    if (!status) { summary.excludedCategory++; continue }
    const age = getAnalyticsAgeGroup(record.ageMonths)
    if (age === 'Tidak diketahui') { summary.missingAge++; continue }
    if (age === 'Tidak valid') { summary.invalidAge++; continue }
    observed.add(status)
    if (!groups.has(age)) groups.set(age, new Map())
    const counts = groups.get(age)
    counts.set(status, (counts.get(status) ?? 0) + 1)
    summary.valid++
  }
  summary.labels = immunizationLabels(observed)
  for (const age of ageGroups) {
    const counts = groups.get(age)
    if (!counts) continue
    const n = [...counts.values()].reduce((sum, count) => sum + count, 0)
    if (n < minCount || [...counts.values()].some(count => small(count, minCount))) {
      summary.suppressed++
      summary.rows.push({ age, state: 'suppressed' })
      continue
    }
    const segments = summary.labels.map(label => {
      const count = counts.get(label) ?? 0
      return { label, count, percent: 100 * count / n }
    })
    summary.displayed += n
    summary.rows.push({ age, state: 'ready', n, segments })
  }
  return summary
}

export function immunizationAgeCoverage(summary) {
  const missing = summary.missingImmunization + summary.missingAge + summary.invalidAge
  return `${formatStatusCount(summary.displayed)} catatan ditampilkan.${summary.excludedCategory ? ` ${formatStatusCount(summary.excludedCategory)} catatan kategori lain tidak disertakan.` : ''}${missing ? ` ${formatStatusCount(missing)} catatan umur/imunisasi kosong atau tidak valid.` : ''}${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
}

export function immunizationAgeInsight(summary) {
  const visible = summary.rows.filter((row) => row.state === 'ready')
  if (!visible.length) return 'Belum ada kelompok umur yang dapat ditampilkan.'
  if (summary.labels.length > 2) return 'Jawaban Sudah, Belum, Ya dan Tidak dihitung terpisah dalam setiap kelompok umur.'
  const label = summary.labels[0]
  const max = Math.max(...visible.map(row => row.segments[0].percent))
  const winners = visible.filter(row => Math.abs(row.segments[0].percent - max) < 1e-9)
  if (visible.length === 1) return `Pada ${visible[0].age}, ${formatStatusPercent(max)} catatan imunisasi yang ditampilkan berjawaban ${label}.`
  if (winners.length > 1) return `Beberapa kelompok umur memiliki proporsi jawaban ${label} tertinggi yang sama.`
  return `Proporsi jawaban ${label} tertinggi terdapat pada kelompok ${winners[0].age} (${formatStatusPercent(max)}) di antara kelompok yang tampil.`
}
