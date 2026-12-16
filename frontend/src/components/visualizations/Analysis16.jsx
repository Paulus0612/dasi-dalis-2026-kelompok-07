import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { summarizeImmunization, immunizationInsight, hygieneCoverage } from '../../utils/hygieneDistribution.js'

export default function Analysis16({ records, loading, error }) {
  const summary = useMemo(() => summarizeImmunization(records), [records])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  return (
    <ChartCard chartId="family-immunization-status" title="Imunisasi rotavirus dan status diare"
      description="Proporsi Diare dan Tidak Diare pada setiap kategori imunisasi."
      state={state} errorMessage={error} coverage={hygieneCoverage(summary)}
      className="nexa-family-immunization" insight={immunizationInsight(summary.rows)}
      limitation="Kategori mengikuti label sumber. Perbedaan komposisi tidak mengukur efektivitas vaksin.">
      <StatusGroupBars rows={summary.rows} mode="percent" />
    </ChartCard>
  )
}
