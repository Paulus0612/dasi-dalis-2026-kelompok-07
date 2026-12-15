import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import {
  formatStatusCount,
  formatStatusPercent,
  getStatusCountScale,
  getStatusDistributionInsight,
  summarizeStatusDistribution,
} from '../../utils/statusDistribution.js'
import '../../styles/analysis-01.css'

export default function Analysis01({ records, loading, error }) {
  const summary = useMemo(() => summarizeStatusDistribution(records), [records])
  const scale = getStatusCountScale(summary.categories)
  const state = loading ? 'loading' : error ? 'error' : summary.valid ? 'ready' : 'empty'
  const coverage = `n = ${formatStatusCount(summary.valid)} status valid dari ${formatStatusCount(summary.total)} observasi terfilter. Status kosong: ${formatStatusCount(summary.missing)}. Status tidak valid: ${formatStatusCount(summary.invalid)}.${summary.valid ? '' : ' Diare: 0; Tidak Diare: 0. Persentase kedua status: N/A.'}`

  return (
    <ChartCard
      chartId="overview-status"
      title="Komposisi status diare"
      description="Perbandingan jumlah dan proporsi catatan pada cakupan filter aktif."
      className="distribution-panel nexa-status-distribution"
      state={state}
      errorMessage={error}
      coverage={coverage}
      insight={getStatusDistributionInsight(summary)}
      limitation="Hasil menggambarkan komposisi label dalam dataset, bukan prevalensi atau risiko diare pada populasi balita."
      showMethod
      showLimitation
      method="Panjang batang menunjukkan jumlah observasi pada setiap status. Persentase = jumlah pada status tersebut dibagi jumlah catatan dengan status Diare atau Tidak Diare yang valid, dikali 100%. Status kosong dan tidak valid dilaporkan terpisah, tidak masuk penyebut."
    >
      <div className="nexa-status-bars" role="group" aria-label="Grafik batang horizontal jumlah observasi menurut status diare">
        {summary.categories.map((category) => (
          <div className="nexa-status-row" key={category.key}>
            <div className="nexa-status-label">
              <span className="nexa-status-name">
                <span className={`nexa-status-swatch ${category.key}`} aria-hidden="true" />
                {category.label}
              </span>
              <span className="nexa-status-value">
                <strong>{formatStatusCount(category.count)}</strong>
                <span>{formatStatusPercent(category.percent)}</span>
              </span>
            </div>
            <div
              className="nexa-status-track"
              title={`${category.label}: ${formatStatusCount(category.count)} dari ${formatStatusCount(summary.valid)} status valid (${formatStatusPercent(category.percent)})`}
              aria-hidden="true"
            >
              <div className={`nexa-status-fill ${category.key}`} style={{ width: `${category.count / scale.max * 100}%` }} />
            </div>
          </div>
        ))}
        <div className="nexa-status-axis" aria-hidden="true">
          {scale.ticks.map((tick) => (
            <span key={tick} style={{ left: `${tick / scale.max * 100}%` }}>{formatStatusCount(tick)}</span>
          ))}
        </div>
        <p className="nexa-status-axis-title">Jumlah observasi</p>
      </div>
    </ChartCard>
  )
}
