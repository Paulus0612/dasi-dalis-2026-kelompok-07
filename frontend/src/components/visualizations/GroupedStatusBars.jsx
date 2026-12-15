import { formatStatusCount, formatStatusPercent, getStatusCountScale } from '../../utils/statusDistribution.js'
import '../../styles/family-health-charts.css'

// Two separate bars per category, on one common axis (count or percent).
export default function GroupedStatusBars({ rows, mode = 'count', labelFor = (label) => label }) {
  const percent = mode === 'percent'
  const scale = percent ? { max: 100, ticks: [0, 25, 50, 75, 100] }
    : getStatusCountScale(rows.flatMap((r) => [{ count: r.diarrhea }, { count: r.nonDiarrhea }]))
  return (
    <div className="nexa-group-chart nexa-paired-chart" role="group" aria-label={percent ? 'Grafik proporsi kedua status' : 'Grafik jumlah kedua status'}>
      <div className="nexa-group-legend">
        <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare</span>
        <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare</span>
      </div>
      {rows.map((row) => (
        <div className="nexa-paired-row" key={row.label}>
          <div className="nexa-group-heading"><strong>{labelFor(row.label)}</strong><small>n = {formatStatusCount(row.n)}</small></div>
          {[
            ['diarrhea', 'Diare', row.diarrhea, row.diarrheaPercent],
            ['non-diarrhea', 'Tidak Diare', row.nonDiarrhea, row.nonDiarrheaPercent],
          ].map(([key, label, count, share]) => {
            const detail = `${labelFor(row.label)} · ${label}: ${formatStatusCount(count)} dari ${formatStatusCount(row.n)} (${formatStatusPercent(share)})`
            return (
              <div key={key} className="nexa-paired-bar" tabIndex={0} title={detail} aria-label={detail}>
                <div className="nexa-group-track"><span className={`nexa-group-fill ${key}`} style={{ width: `${(percent ? share : count) / scale.max * 100}%` }} /></div>
                <span className="nexa-paired-value">{percent ? formatStatusPercent(share) : formatStatusCount(count)}</span>
              </div>
            )
          })}
        </div>
      ))}
      <div className="nexa-paired-axis"><div className="nexa-group-axis" aria-hidden="true">
        {scale.ticks.map((tick) => <span key={tick} style={{ left: `${tick / scale.max * 100}%` }}>{formatStatusCount(tick)}{percent ? '%' : ''}</span>)}
      </div><span /></div>
      <p className="nexa-group-axis-title">{percent ? 'Proporsi dalam kelompok' : 'Jumlah observasi'}</p>
    </div>
  )
}
