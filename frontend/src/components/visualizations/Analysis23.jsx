import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import { DATE_PRECISIONS, summarizeDateCompleteness, dateCompletenessInsight } from '../../utils/recordQuality.js'
import { formatStatusCount as count, formatStatusPercent as pct } from '../../utils/statusDistribution.js'

export default function Analysis23({ records, loading, error }) {
  const summary = useMemo(() => summarizeDateCompleteness(records), [records])
  const state = loading ? 'loading' : error ? 'error' : records.length && summary.valid ? 'ready' : 'empty'
  const coverage = `${count(summary.displayed)} catatan ditampilkan. Status kosong: ${count(summary.missingStatus)}; tidak valid: ${count(summary.invalidStatus)}.${summary.suppressed ? ` ${summary.suppressed} kelompok disembunyikan.` : ''}`
  return (
    <ChartCard chartId="quality-date-completeness" title="Kelengkapan tanggal menurut status diare"
      description="Komposisi presisi tanggal diagnosis pada setiap status."
      state={state} errorMessage={error} coverage={coverage} insight={dateCompletenessInsight(summary)}
      className="nexa-quality-date">
      <div className="nexa-quality-chart" role="group" aria-label="Batang 100 persen presisi tanggal">
        <div className="nexa-quality-legend">{DATE_PRECISIONS.map(item => <span key={item.key}><i style={{ backgroundColor: item.color }}/>{item.label}</span>)}</div>
        {summary.rows.map(row => <div key={row.label} className="nexa-quality-date-row">
          <div className="nexa-quality-row-label"><strong>{row.label}</strong>{row.state === 'ready' && <small>n = {count(row.n)}</small>}</div>
          {row.state === 'ready' ? <>
            <div className="nexa-quality-stack">
              {row.segments.filter(segment => segment.count > 0).map(segment => {
                const detail = `${row.label} · ${segment.label}: ${count(segment.count)} dari ${count(row.n)} (${pct(segment.percent)})`
                return <div key={segment.key} role="img" tabIndex={0} aria-label={detail} title={detail} className={`nexa-quality-segment ${segment.key}`} style={{ width: `${segment.percent}%`, backgroundColor: segment.color }}>{segment.percent >= 16 && pct(segment.percent)}</div>
              })}
            </div>
            <div className="nexa-quality-date-counts">{row.segments.map(segment => <span key={segment.key}><i style={{ backgroundColor: segment.color }}/>{segment.label} <strong>{count(segment.count)}</strong> <small>({pct(segment.percent)})</small></span>)}</div>
          </> : <div className={`nexa-quality-unavailable ${row.state}`}>{row.state === 'suppressed' ? 'Disembunyikan' : 'N/A'}</div>}
        </div>)}
        <div className="nexa-quality-axis" aria-hidden="true">{[0,25,50,75,100].map(tick => <span key={tick}>{tick}%</span>)}</div>
        <p className="nexa-quality-caption">Proporsi dalam masing-masing status</p>
      </div>
    </ChartCard>
  )
}
