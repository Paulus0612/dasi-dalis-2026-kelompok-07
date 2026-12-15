import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import GroupedStatusBars from './GroupedStatusBars'
import StatusGroupBars from './StatusGroupBars'
import { factorCoverage } from '../../utils/familyHealthDistribution.js'
import '../../styles/family-health-charts.css'

export default function FactorStatusChart({ records, loading, error, chartId, title, description, summarize, getInsight, limitation, stacked = false, labelFor, className = '' }) {
  const [mode, setMode] = useState('count')
  const summary = useMemo(() => summarize(records), [records, summarize])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  const controls = !stacked && state === 'ready' ? (
    <div className="nexa-factor-controls" role="group" aria-label="Satuan grafik">
      <span>Tampilan</span>
      <button type="button" aria-pressed={mode === 'count'} onClick={() => setMode('count')}>Jumlah</button>
      <button type="button" aria-pressed={mode === 'percent'} onClick={() => setMode('percent')}>Proporsi</button>
    </div>
  ) : null
  return (
    <ChartCard chartId={chartId} title={title} description={description} className={className}
      controls={controls} state={state} errorMessage={error} coverage={factorCoverage(summary)}
      insight={getInsight(summary.rows)} limitation={limitation}>
      {stacked ? <StatusGroupBars rows={summary.rows} mode="percent" /> : <GroupedStatusBars rows={summary.rows} mode={mode} labelFor={labelFor} />}
    </ChartCard>
  )
}
