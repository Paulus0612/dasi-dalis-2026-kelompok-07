import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import { getProfileCoverage, getLargestGroupInsight, summarizeAgeStatus } from '../../utils/profileDistribution.js'
import { formatStatusCount, getStatusCountScale } from '../../utils/statusDistribution.js'
import '../../styles/profile-charts.css'

export default function Analysis02({ records, loading, error }) {
  const summary = useMemo(() => summarizeAgeStatus(records), [records])
  const { max } = getStatusCountScale(summary.rows.flatMap((row) => [
    { count: row.diarrhea }, { count: row.nonDiarrhea },
  ]))
  const state = loading ? 'loading' : error ? 'error' : summary.total ? 'ready' : 'empty'

  return (
    <ChartCard chartId="profile-age" title="Sebaran umur dan status diare"
      description="Jumlah catatan per kelompok umur dan status."
      className="nexa-profile-age" state={state} errorMessage={error}
      coverage={getProfileCoverage(summary)}
      insight={getLargestGroupInsight(summary.rows, 'umur')}
      limitation="Jumlah catatan bukan risiko menurut umur. Umur 60 bulan dipisahkan hingga cakupan dikonfirmasi."
      method="Kelompok umur mengikuti filter analitik yang telah tersedia. Setiap batang dihitung dari jumlah catatan berstatus valid; nilai umur kosong atau tidak valid dikelompokkan terpisah. Kedua sisi memakai skala jumlah yang sama. Status kosong atau tidak valid tidak masuk batang.">
      <div className="nexa-age-chart" role="group" aria-label="Grafik batang dua arah berdasarkan kelompok umur">
        <div className="nexa-age-heading">
          <span>Kelompok umur</span>
          <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare</span>
          <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare</span>
        </div>
        {summary.rows.map((row) => (
          <div className="nexa-age-row" key={row.label}>
            <div className="nexa-age-name">
              <strong>{row.label}</strong>
              <small>n = {formatStatusCount(row.n)}{row.total !== row.n ? ` / ${formatStatusCount(row.total)}` : ''}</small>
              {row.total !== row.n && <small>Kosong: {row.missing}; tidak valid: {row.invalid}</small>}
            </div>
            {[['non-diarrhea', row.nonDiarrhea, 'Tidak Diare'], ['diarrhea', row.diarrhea, 'Diare']].map(([key, count, label]) => (
              <div className={`nexa-age-half ${key}`} key={key} title={`${row.label}: ${label} ${formatStatusCount(count)} dari ${formatStatusCount(row.n)} status valid`}>
                <strong>{formatStatusCount(count)}</strong>
                <div className="nexa-group-track" aria-hidden="true">
                  <span className={`nexa-group-fill ${key}`} style={{ width: `${count / max * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        ))}
        <div className="nexa-age-axis" aria-hidden="true">
          <span /><span>{formatStatusCount(max)} <b>0</b></span><span>{formatStatusCount(max)}</span>
        </div>
        <p className="nexa-group-axis-title">Jumlah observasi</p>
      </div>
    </ChartCard>
  )
}
