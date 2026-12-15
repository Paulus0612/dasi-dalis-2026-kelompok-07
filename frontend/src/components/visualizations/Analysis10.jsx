import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { summarizeFoodStatus, foodStatusInsight } from '../../utils/nutritionDistribution.js'
import { formatStatusCount } from '../../utils/statusDistribution.js'
import '../../styles/nutrition-charts.css'

export default function Analysis10({ records, loading, error }) {
  const summary = useMemo(() => summarizeFoodStatus(records), [records])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  const coverage = `${formatStatusCount(summary.displayed)} dari ${formatStatusCount(summary.valid)} catatan dengan makanan dan status valid ditampilkan. Makanan kosong: ${summary.missingFood}; status kosong: ${summary.missingStatus}; tidak valid: ${summary.invalidStatus}.${summary.suppressed ? ` ${summary.suppressed} kelompok kecil disembunyikan.` : ''}`
  return (
      <ChartCard chartId="nutrition-food-status" title="Komposisi status diare menurut jenis makanan"
        description="Perbandingan proporsi kedua status pada masing-masing kategori makanan tercatat."
        className="nexa-nutrition-wide" state={state} errorMessage={error} coverage={coverage}
        insight={foodStatusInsight(summary.rows)} limitation="Perbedaan komposisi bukan bukti hubungan sebab akibat; konsumsi dapat berubah setelah diare.">
        <StatusGroupBars rows={summary.rows} mode="percent" />
      </ChartCard>
  )
}
