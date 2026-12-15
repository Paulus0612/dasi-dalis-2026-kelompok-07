import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import { summarizeHandwashing, handwashingInsight, hygieneCoverage } from '../../utils/hygieneDistribution.js'
import { formatStatusCount, formatStatusPercent } from '../../utils/statusDistribution.js'

export default function Analysis14({ records, loading, error }) {
  const summary = useMemo(() => summarizeHandwashing(records), [records])
  const state = loading ? 'loading' : error ? 'error' : !records.length ? 'empty' : 'ready'
  return (
    <ChartCard chartId="family-handwashing" title="Kebiasaan cuci tangan dan status diare"
      description="Komposisi status diare berdasarkan kebiasaan cuci tangan yang tercatat."
      state={state} errorMessage={error} coverage={hygieneCoverage(summary)}
      insight={handwashingInsight(summary.rows)} limitation="Tidak tersedia rincian waktu, sabun, atau kualitas praktik cuci tangan; hasil bersifat deskriptif.">
      <div className="nexa-handwash-chart" role="group" aria-label="Grafik batang vertikal 100 persen menurut kebiasaan cuci tangan">
        <div className="nexa-group-legend">
          <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare</span>
          <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare</span>
        </div>
        <div className="nexa-handwash-plot">
          <div className="nexa-handwash-yaxis" aria-hidden="true">{[100, 75, 50, 25, 0].map((tick) => <span key={tick}>{tick}%</span>)}</div>
          <div className="nexa-handwash-columns">
            {summary.slots.map((row) => {
              const label = `Cuci tangan: ${row.label}`
              const detail = row.state === 'ready' ? `${label}. Diare ${formatStatusCount(row.diarrhea)} (${formatStatusPercent(row.diarrheaPercent)}); Tidak Diare ${formatStatusCount(row.nonDiarrhea)} (${formatStatusPercent(row.nonDiarrheaPercent)}); n = ${formatStatusCount(row.n)}.` : `${label}: ${row.state === 'empty' ? 'Tidak ada status valid' : 'Disembunyikan'}.`
              return <div key={row.label} className="nexa-handwash-column">
                <div tabIndex={0} role="img" aria-label={detail} title={detail} className={`nexa-handwash-stack ${row.state}`}>
                  {row.state === 'ready' ? <>
                    <div className="nexa-handwash-segment non-diarrhea" style={{ height: `${row.nonDiarrheaPercent}%` }}>{row.nonDiarrheaPercent >= 15 && <span>{formatStatusPercent(row.nonDiarrheaPercent)}</span>}</div>
                    <div className="nexa-handwash-segment diarrhea" style={{ height: `${row.diarrheaPercent}%` }}>{row.diarrheaPercent >= 15 && <span>{formatStatusPercent(row.diarrheaPercent)}</span>}</div>
                  </> : <span>{row.state === 'empty' ? 'N/A' : '—'}</span>}
                </div>
              </div>
            })}
          </div>
        </div>
        <div className="nexa-handwash-labels">
          {summary.slots.map((row) => <div key={row.label}>
            <strong>{row.label}</strong>
            {row.state === 'ready' ? <>
              <small>n = {formatStatusCount(row.n)}</small>
              <small>Diare: {formatStatusCount(row.diarrhea)} · {formatStatusPercent(row.diarrheaPercent)}</small>
              <small>Tidak Diare: {formatStatusCount(row.nonDiarrhea)} · {formatStatusPercent(row.nonDiarrheaPercent)}</small>
            </> : <small>{row.state === 'empty' ? 'Tidak ada status valid' : 'Disembunyikan'}</small>}
          </div>)}
        </div>
        <p className="nexa-group-axis-title">Cuci tangan · Proporsi status dalam kelompok</p>
      </div>
    </ChartCard>
  )
}
