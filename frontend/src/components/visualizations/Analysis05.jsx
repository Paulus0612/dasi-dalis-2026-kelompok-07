import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { getDistrictInsight, summarizeDistrictRanking } from '../../utils/districtRanking.js'
import { MIN_AGGREGATE_COUNT } from '../../utils/analyticsPrivacy.js'
import { formatStatusCount, getStatusCountScale } from '../../utils/statusDistribution.js'
import '../../styles/anthropometry-charts.css'

export default function Analysis05({ records, loading, error }) {
  const [showAll, setShowAll] = useState(false)
  const summary = useMemo(() => summarizeDistrictRanking(records), [records])
  const scale = getStatusCountScale(summary.rows)
  const rows = showAll ? summary.rows : summary.rows.slice(0, 10)
  const state = loading ? 'loading' : error ? 'error' : !summary.diarrhea ? 'empty'
    : summary.diarrhea < MIN_AGGREGATE_COUNT ? 'suppressed' : 'ready'
  const unknown = summary.unknown > 0 && summary.unknown < MIN_AGGREGATE_COUNT
    ? 'disembunyikan' : formatStatusCount(summary.unknown)
  const coverage = `Cakupan: ${formatStatusCount(summary.total)} observasi. Catatan Diare tanpa pasangan wilayah lengkap: ${unknown}. ${summary.suppressed ? `${summary.suppressed} kelompok di bawah batas tampilan sementara. ` : ''}`
  return (
    <ChartCard chartId="profile-district" title="Peringkat catatan diare per kecamatan"
      description="Jumlah catatan Diare menurut pasangan kabupaten dan kecamatan."
      className="nexa-district-rank" state={state} errorMessage={error}
      coverage={coverage} insight={getDistrictInsight(summary)}
      limitation="Peringkat jumlah catatan bukan insiden atau risiko wilayah; nama wilayah belum diverifikasi.">
      {summary.rows.length ? (
        <div className="nexa-rank-chart">
          <div className="nexa-rank-toolbar">
            <span>{rows.length} dari {summary.rows.length} wilayah yang dapat ditampilkan</span>
            {summary.rows.length > 10 && <button type="button" className="nexa-rank-toggle" onClick={() => setShowAll((value) => !value)}>{showAll ? 'Tampilkan 10 teratas' : 'Tampilkan semua'}</button>}
          </div>
          <div className="nexa-rank-scroll" role="group" aria-label="Peringkat jumlah observasi Diare">
            {rows.map((row) => (
              <div className="nexa-rank-row" key={row.key}>
                <div className="nexa-rank-name"><strong>{row.district}</strong><small>{row.county}</small></div>
                <div className="nexa-rank-track" aria-hidden="true">
                  <span style={{ width: `${row.count / scale.max * 100}%` }}><i /></span>
                </div>
                <strong className="nexa-rank-count">{formatStatusCount(row.count)}</strong>
              </div>
            ))}
          </div>
          <div className="nexa-rank-axis" aria-hidden="true"><span /><div>{scale.ticks.map((tick) => <span key={tick} style={{ left: `${tick / scale.max * 100}%` }}>{formatStatusCount(tick)}</span>)}</div><span /></div>
          <p className="nexa-group-axis-title">Jumlah observasi Diare</p>
        </div>
      ) : <p className="nexa-chart-empty">Tidak ada pasangan wilayah lengkap yang memenuhi batas tampilan.</p>}
    </ChartCard>
  )
}
