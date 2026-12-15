import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { summarizeImmunization, immunizationInsight, hygieneCoverage } from '../../utils/hygieneDistribution.js'

export default function Analysis16({ records, loading, error }) {
  const summary = useMemo(() => summarizeImmunization(records), [records])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  return (
    <ChartCard chartId="family-immunization-status" title="Imunisasi rotavirus dan status diare"
      description="Komposisi status diare pada catatan imunisasi dengan jawaban Ya atau Tidak."
      state={state} errorMessage={error} coverage={hygieneCoverage(summary)}
      className="nexa-family-immunization" insight={immunizationInsight(summary.rows)}
      limitation="Hanya kategori Ya/Tidak yang disertakan; kategori lain tidak diubah atau disamakan. Perbedaan komposisi tidak mengukur efektivitas vaksin.">
      <StatusGroupBars rows={summary.rows} mode="percent" />
    </ChartCard>
  )
}
