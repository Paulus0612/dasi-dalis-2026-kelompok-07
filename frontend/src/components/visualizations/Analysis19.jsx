import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { summarizeStoolShape, clinicalCoverage, stoolShapeInsight } from '../../utils/clinicalDistribution.js'

export default function Analysis19({ records, loading, error }) {
  const summary = useMemo(() => summarizeStoolShape(records), [records])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  return (
    <ChartCard chartId="clinical-stool-shape" title="Bentuk feses dan status diare"
      description="Komposisi kedua status pada setiap bentuk feses yang tercatat."
      state={state} errorMessage={error} coverage={clinicalCoverage(summary)}
      insight={stoolShapeInsight(summary)} limitation="Hubungan ini dapat mencerminkan definisi label. Tidak menunjukkan sebab-akibat atau menjadi fitur prediksi risiko.">
      <StatusGroupBars rows={summary.rows} mode="percent" />
    </ChartCard>
  )
}
