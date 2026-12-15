import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeStoolFrequency, clinicalCoverage, stoolFrequencyInsight } from '../../utils/clinicalDistribution.js'
import { formatStatusCount, formatStatusPercent, getStatusCountScale } from '../../utils/statusDistribution.js'

export default function Analysis18({ records, loading, error }) {
  const summary = useMemo(() => summarizeStoolFrequency(records), [records])
  const [mode, setMode] = useState('count')
  const isPercent = mode === 'percent'
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : 'empty'
  const scale = isPercent ? { max: 100, ticks: [0, 25, 50, 75, 100] } : getStatusCountScale(summary.rows.filter(row => row.state === 'ready').flatMap(row => [{ count: row.diarrhea }, { count: row.nonDiarrhea }]))
  const controls = <div className="nexa-factor-controls" role="group" aria-label="Satuan grafik frekuensi BAB"><span>Tampilan</span>{[['count', 'Jumlah'], ['percent', 'Proporsi']].map(([value, label]) => <button key={value} type="button" aria-pressed={mode === value} onClick={() => setMode(value)}>{label}</button>)}</div>
  return (
    <ChartCard chartId="clinical-bab" title="Frekuensi BAB dan status diare"
      description="Distribusi jumlah BAB dalam 24 jam terakhir menurut kedua status."
      state={state} errorMessage={error} coverage={clinicalCoverage(summary)} controls={controls}
      insight={stoolFrequencyInsight(summary)} limitation="Distribusi gejala saat pencatatan, bukan faktor risiko sebelum kejadian. Variabel ini tidak digunakan untuk fitur model risiko.">
      <div className="nexa-clinical-chart" role="group" aria-label="Grafik batang frekuensi BAB">
        <div className="nexa-group-legend">
          <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare · n = {formatStatusCount(summary.diarrheaTotal)}</span>
          <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare · n = {formatStatusCount(summary.nonDiarrheaTotal)}</span>
        </div>
        <p className="nexa-clinical-axis-caption">{isPercent ? 'Persentase dalam masing-masing status' : 'Jumlah observasi'}</p>
        <div className="nexa-clinical-scroll" tabIndex={0} aria-label="Area grafik dapat digeser secara horizontal">
          <div className="nexa-clinical-plot" style={{ minWidth: `${Math.max(220, summary.rows.length * (isPercent ? 84 : 58) + 46)}px` }}>
            <div className="nexa-clinical-y" aria-hidden="true">{scale.ticks.map(tick => <span key={tick} style={{ bottom: `${tick / scale.max * 100}%` }}>{formatStatusCount(tick)}{isPercent ? '%' : ''}</span>)}</div>
            <div className="nexa-clinical-bars" style={{ gridTemplateColumns: `repeat(${summary.rows.length}, minmax(${isPercent ? 72 : 44}px, 1fr))` }}>
              {scale.ticks.map(tick => <i key={tick} className="nexa-clinical-gridline" style={{ bottom: `${tick / scale.max * 100}%` }} aria-hidden="true" />)}
              {summary.rows.map(row => {
                const label = `${row.frequency} kali BAB`
                return <div key={row.frequency} className="nexa-clinical-slot">
                  {row.state === 'ready' ? <div className="nexa-clinical-pair">{[
                    ['diarrhea', 'Diare', row.diarrhea, row.diarrheaPercent, summary.diarrheaTotal],
                    ['non-diarrhea', 'Tidak Diare', row.nonDiarrhea, row.nonDiarrheaPercent, summary.nonDiarrheaTotal],
                  ].map(([key, status, count, share, denom]) => {
                    const value = isPercent ? share : count
                    const detail = `${label} · ${status}: ${formatStatusCount(count)} dari ${formatStatusCount(denom)} catatan status dengan BAB valid (${formatStatusPercent(share)}).`
                    return <div key={key} className="nexa-clinical-bar-area" tabIndex={0} title={detail} aria-label={detail} role="img">
                      {value === null ? <span className="nexa-clinical-no-value">N/A</span> : <div className={`nexa-clinical-bar ${key}`} style={{ height: `${value / scale.max * 100}%` }}><span>{isPercent ? formatStatusPercent(value) : formatStatusCount(value)}</span></div>}
                    </div>
                  })}</div> : <div className="nexa-clinical-hidden" title="Kelompok disembunyikan" aria-label={`${label}: kelompok disembunyikan`}>—</div>}
                  <span className="nexa-clinical-xlabel">{formatStatusCount(row.frequency)}</span>
                </div>
              })}
            </div>
          </div>
        </div>
        <p className="nexa-group-axis-title">Frekuensi BAB (kali per 24 jam)</p>
      </div>
    </ChartCard>
  )
}
