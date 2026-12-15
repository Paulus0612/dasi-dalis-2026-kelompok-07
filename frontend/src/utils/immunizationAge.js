import { ANALYTICS_AGE_GROUPS, getAnalyticsAgeGroup } from './analyticsFilters.js'
import { immunizationCategory } from './hygieneDistribution.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'
import { formatStatusCount, formatStatusPercent } from './statusDistribution.js'

const ageGroups = ANALYTICS_AGE_GROUPS.slice(0, -2)
const small = (count, min) => count > 0 && count < min

// The Ya/Tidak slice is identical to Analysis16; no outcome filter is used here.
// Each age denominator is the count of explicit Ya/Tidak responses for that age.
export function summarizeImmunizationAge(records, minCount = MIN_AGGREGATE_COUNT) {
  const summary = { total: records.length, valid: 0, displayed: 0, excludedCategory: 0, missingImmunization: 0, missingAge: 0, invalidAge: 0, suppressed: 0, rows: [] }
  const groups = new Map()
  for (const record of records) {
    if (!String(record.rotavirus ?? '').trim()) { summary.missingImmunization++; continue }
    const status = immunizationCategory(record.rotavirus)
    if (!status) { summary.excludedCategory++; continue }
    const age = getAnalyticsAgeGroup(record.ageMonths)
    if (age === 'Tidak diketahui') { summary.missingAge++; continue }
    if (age === 'Tidak valid') { summary.invalidAge++; continue }
    if (!groups.has(age)) groups.set(age, { yes: 0, no: 0 })
    groups.get(age)[status === 'Ya' ? 'yes' : 'no']++
    summary.valid++
  }
  for (const age of ageGroups) {
    if (!groups.has(age)) continue
    const { yes, no } = groups.get(age)
    const n = yes + no
    if (n < minCount || small(yes, minCount) || small(no, minCount)) {
      summary.suppressed++
      summary.rows.push({ age, state: 'suppressed' })
      continue
    }
    summary.displayed += n
    summary.rows.push({ age, state: 'ready', yes, no, n, yesPercent: 100 * yes / n, noPercent: 100 * no / n })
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
  const max = Math.max(...visible.map((row) => row.yesPercent))
  const winners = visible.filter((row) => Math.abs(row.yesPercent - max) < 1e-9)
  if (visible.length === 1) return `Pada ${visible[0].age}, ${formatStatusPercent(max)} catatan imunisasi yang ditampilkan berjawaban Ya.`
  if (winners.length > 1) return 'Beberapa kelompok umur memiliki proporsi jawaban Ya tertinggi yang sama.'
  return `Proporsi jawaban Ya tertinggi terdapat pada kelompok ${winners[0].age} (${formatStatusPercent(max)}) di antara kelompok yang tampil.`
}
