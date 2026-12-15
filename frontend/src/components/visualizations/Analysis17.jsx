import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import { summarizeImmunizationAge, immunizationAgeCoverage, immunizationAgeInsight } from '../../utils/immunizationAge.js'
import { formatStatusCount, formatStatusPercent } from '../../utils/statusDistribution.js'

export default function Analysis17({ records, loading, error }) {
  const summary = useMemo(() => summarizeImmunizationAge(records), [records])
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : 'empty'
  return (
    <ChartCard chartId="family-immunization-age" title="Imunisasi rotavirus menurut umur"
      description="Distribusi jawaban Ya dan Tidak pada setiap kelompok umur."
      state={state} errorMessage={error} coverage={immunizationAgeCoverage(summary)}
      className="nexa-family-immunization-age" insight={immunizationAgeInsight(summary)}
      limitation="Hanya catatan Ya/Tidak yang dianalisis. Komposisi ini bukan cakupan imunisasi populasi; kelayakan umur dan jadwal vaksin tidak tersedia.">
      <div className="nexa-group-chart nexa-immunization-age-chart" role="group" aria-label="Grafik komposisi imunisasi menurut umur">
        <div className="nexa-group-legend">
          <span className="nexa-group-label"><i className="nexa-group-dot vaccine-yes" />Ya</span>
          <span className="nexa-group-label"><i className="nexa-group-dot vaccine-no" />Tidak</span>
        </div>
        <div className="nexa-vaccine-scroll" tabIndex={0} aria-label="Area grafik dapat digeser secara horizontal">
          <div className="nexa-vaccine-plot" style={{ minWidth: `${Math.max(200, summary.rows.length * 48 + 36)}px` }}>
            <div className="nexa-vaccine-yaxis" aria-hidden="true">{[100, 75, 50, 25, 0].map(tick => <span key={tick}>{tick}%</span>)}</div>
            <div className="nexa-vaccine-columns" style={{ gridTemplateColumns: `repeat(${summary.rows.length}, minmax(40px, 1fr))` }}>
              {summary.rows.map(row => {
                const detail = row.state === 'ready' ? `${row.age} · Ya ${formatStatusCount(row.yes)} (${formatStatusPercent(row.yesPercent)}) · Tidak ${formatStatusCount(row.no)} (${formatStatusPercent(row.noPercent)}) · n = ${formatStatusCount(row.n)}` : `${row.age} · Disembunyikan`
                return <div key={row.age} className="nexa-vaccine-column">
                  <div className={`nexa-vaccine-stack ${row.state}`} tabIndex={0} role="img" title={detail} aria-label={detail}>
                    {row.state === 'ready' ? <>
                      <span className="nexa-vaccine-segment vaccine-no" style={{ height: `${row.noPercent}%` }}>{row.noPercent >= 22 && formatStatusPercent(row.noPercent)}</span>
                      <span className="nexa-vaccine-segment vaccine-yes" style={{ height: `${row.yesPercent}%` }}>{row.yesPercent >= 22 && formatStatusPercent(row.yesPercent)}</span>
                    </> : <span>—</span>}
                  </div>
                  <div className="nexa-vaccine-label" title={row.age}>
                    <strong>{row.age.split(' bulan')[0]}</strong>
                    <small>{row.state === 'ready' ? `n=${formatStatusCount(row.n)}` : '—'}</small>
                  </div>
                </div>
              })}
            </div>
          </div>
        </div>
        <p className="nexa-group-axis-title">Kelompok umur (bulan) · proporsi jawaban imunisasi</p>
      </div>
    </ChartCard>
  )
}
