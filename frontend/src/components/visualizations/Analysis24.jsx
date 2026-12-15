import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeColumnCompleteness, columnCompletenessInsight } from '../../utils/recordQuality.js'
import { formatStatusCount as count, formatStatusPercent as pct } from '../../utils/statusDistribution.js'

// The display starts with the most incomplete columns; every source column remains accessible.
export default function Analysis24({ records, columns, loading, error }) {
  const summary = useMemo(() => summarizeColumnCompleteness(records, columns), [records, columns])
  const [showAll, setShowAll] = useState(false)
  const rows = showAll ? summary.rows : summary.rows.slice(0, 6)
  const state = loading ? 'loading' : error ? 'error' : records.length ? 'ready' : 'empty'
  const coverage = `${count(summary.total)} observasi terfilter; ${summary.rows.length} kolom sumber. Nilai kosong mengikuti data hasil cleaning.${summary.suppressed ? ` ${summary.suppressed} kolom disembunyikan.` : ''}${summary.unavailable && records.length ? ` ${summary.unavailable} kolom tidak tersedia.` : ''}`
  return (
    <ChartCard chartId="quality-column-completeness" title="Kelengkapan kolom dataset"
      description="Persentase nilai kosong pada setiap kolom, diurutkan dari yang tertinggi."
      className="nexa-quality-columns" state={state} errorMessage={error} coverage={coverage} insight={columnCompletenessInsight(summary)}>
      <div className="nexa-quality-chart" role="group" aria-label="Grafik batang horizontal persentase nilai kosong per kolom">
        <div className="nexa-quality-toolbar"><span>{rows.length} dari {summary.rows.length} kolom</span><button type="button" className="nexa-quality-toggle" onClick={() => setShowAll(value => !value)} aria-expanded={showAll}>{showAll ? 'Ringkas' : `Tampilkan semua ${summary.rows.length} kolom`}</button></div>
        <div className="nexa-quality-column-list">
          {rows.map(row => {
            const ready = row.state === 'ready'
            const detail = ready ? `${row.label}: ${count(row.missing)} dari ${count(row.n)} kosong (${pct(row.percent)})${row.invalid !== undefined ? `; TD berupa titik (tidak valid): ${count(row.invalid)}` : ''}` : `${row.label}: ${row.state === 'suppressed' ? 'Disembunyikan' : 'N/A'}`
            return <div className="nexa-quality-column-row" key={row.field}>
              <div className="nexa-quality-row-label"><strong>{row.label}</strong><small>{ready ? `${count(row.missing)}/${count(row.n)} · ${pct(row.percent)}` : row.state === 'suppressed' ? 'Disembunyikan' : 'N/A'}</small></div>
              <div className={`nexa-quality-missing-track ${row.state}`} role="img" tabIndex={0} aria-label={detail} title={detail}>{ready && <span style={{ width: `${row.percent}%` }}/>}</div>
              {ready && row.invalid > 0 && <small className="nexa-quality-caption">TD berupa titik (tidak valid): {count(row.invalid)}</small>}
            </div>
          })}
        </div>
        <div className="nexa-quality-axis" aria-hidden="true">{[0,25,50,75,100].map(tick => <span key={tick}>{tick}%</span>)}</div>
        <p className="nexa-quality-caption">Persentase nilai kosong</p>
      </div>
    </ChartCard>
  )
}
