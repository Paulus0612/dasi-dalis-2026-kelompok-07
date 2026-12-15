import { normalizeDiarrheaStatus } from './analyticsFilters.js'
import { formatStatusCount } from './statusDistribution.js'
import { MIN_AGGREGATE_COUNT } from './analyticsPrivacy.js'

export function summarizeDistrictRanking(records, minCount = MIN_AGGREGATE_COUNT) {
  const groups = new Map()
  let diarrhea = 0
  let unknown = 0
  for (const record of records) {
    if (normalizeDiarrheaStatus(record.diarrheaStatus) !== 'Diare') continue
    diarrhea += 1
    const county = String(record.county ?? '').trim()
    const district = String(record.district ?? '').trim()
    if (!county || !district) { unknown += 1; continue }
    const key = JSON.stringify([county, district])
    const row = groups.get(key) || { key, county, district, count: 0 }
    row.count += 1
    groups.set(key, row)
  }
  const allRows = [...groups.values()].sort((a, b) => b.count - a.count
    || a.county.localeCompare(b.county, 'id-ID') || a.district.localeCompare(b.district, 'id-ID'))
  const rows = allRows.filter((row) => row.count >= minCount)
  return { total: records.length, diarrhea, unknown, rows, suppressed: allRows.length - rows.length }
}
export function getDistrictInsight(summary) {
  if (!summary.rows.length) return 'Belum ada kecamatan dengan jumlah catatan yang memenuhi batas tampilan.'
  const first = summary.rows[0]
  const ties = summary.rows.filter((row) => row.count === first.count).length
  if (ties > 1) return `${ties} pasangan wilayah memiliki jumlah catatan Diare tertinggi yang sama (${formatStatusCount(first.count)}).`
  return `${first.district}, ${first.county} memiliki catatan Diare terbanyak di antara wilayah yang ditampilkan.`
}
