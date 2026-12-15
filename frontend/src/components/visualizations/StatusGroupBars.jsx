import { formatStatusCount, formatStatusPercent, getStatusCountScale } from '../../utils/statusDistribution.js'
import '../../styles/profile-charts.css'

// Shared stacked chart: a common count scale or 100% within each valid group.
export default function StatusGroupBars({ rows, mode }) {
  const percentMode = mode === 'percent'
  const scale = percentMode ? { max: 100, ticks: [0, 25, 50, 75, 100] }
    : getStatusCountScale(rows.map((row) => ({ count: row.n })))
  return (
    <div className="nexa-group-chart" role="group" aria-label={percentMode ? 'Grafik komposisi status dalam tiap kelompok' : 'Grafik jumlah observasi per kelompok'}>
      <div className="nexa-group-legend">
        <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare</span>
        <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare</span>
      </div>
      {rows.map((row) => (
        <div className="nexa-group-row" key={row.label}>
          <div className="nexa-group-heading">
            <strong>{row.label}</strong><small>n = {formatStatusCount(row.n)}</small>
          </div>
          <div className="nexa-group-track stacked" title={`${row.label}: ${formatStatusCount(row.n)} dari seluruh status valid (${formatStatusPercent(row.share)}).`}>
            {row.n ? (
              [['diarrhea', 'Diare', row.diarrhea, row.diarrheaPercent], ['non-diarrhea', 'Tidak Diare', row.nonDiarrhea, row.nonDiarrheaPercent]].map(([key, label, count, percent]) => (
                <span key={key} className={`nexa-group-fill ${key}`}
                  style={{ width: `${percentMode ? percent : count / scale.max * 100}%` }}
                  title={`${row.label} — ${label}: ${formatStatusCount(count)} dari ${formatStatusCount(row.n)} (${formatStatusPercent(percent)}). Pangsa kelompok: ${formatStatusPercent(row.share)} dari seluruh status valid.`} />
              ))
            ) : <span className="nexa-group-na">N/A — tidak ada status valid</span>}
          </div>
          <div className="nexa-group-values">
            <span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />{formatStatusCount(row.diarrhea)} · {formatStatusPercent(row.diarrheaPercent)}</span>
            <span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />{formatStatusCount(row.nonDiarrhea)} · {formatStatusPercent(row.nonDiarrheaPercent)}</span>
          </div>
          {row.total !== row.n && <small className="nexa-group-excluded">Status kosong: {formatStatusCount(row.missing)}; tidak valid: {formatStatusCount(row.invalid)}.</small>}
        </div>
      ))}
      <div className="nexa-group-axis" aria-hidden="true">
        {scale.ticks.map((tick) => <span key={tick} style={{ left: `${tick / scale.max * 100}%` }}>{formatStatusCount(tick)}{percentMode ? '%' : ''}</span>)}
      </div>
      <p className="nexa-group-axis-title">{percentMode ? 'Proporsi dalam kelompok' : 'Jumlah observasi'}</p>
    </div>
  )
}
