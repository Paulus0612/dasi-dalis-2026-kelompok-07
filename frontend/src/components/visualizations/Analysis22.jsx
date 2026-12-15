import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeDiagnosisTrend, diagnosisLineSegments, diagnosisTrendInsight, diagnosisTrendCoverage, formatDiagnosisMonth } from '../../utils/diagnosisTrend.js'
import { getStatusCountScale, formatStatusCount as count } from '../../utils/statusDistribution.js'
import '../../styles/diagnosis-trend.css'

const series = [{ key: 'diarrhea', label: 'Diare', color: 'var(--nexa-diare)' }, { key: 'nonDiarrhea', label: 'Tidak Diare', color: 'var(--nexa-tidak-diare)' }]
function describe(row) {
  if (row.state === 'empty') return `${formatDiagnosisMonth(row.key)} · N/A (tidak ada catatan valid).`
  if (row.state === 'suppressed') return `${formatDiagnosisMonth(row.key)} · Kelompok disembunyikan.`
  return `${formatDiagnosisMonth(row.key)} · Diare ${count(row.diarrhea)} · Tidak Diare ${count(row.nonDiarrhea)} · n = ${count(row.n)}`
}
export default function Analysis22({ records, loading, error }) {
  const summary = useMemo(() => summarizeDiagnosisTrend(records), [records])
  const [active, setActive] = useState(null)
  const selected = summary.rows.find(row => row.key === active)
  const ready = summary.rows.filter(row => row.state === 'ready')
  const scale = getStatusCountScale(ready.flatMap(row => [{ count: row.diarrhea }, { count: row.nonDiarrhea }]))
  const width = Math.max(540, 80 + summary.rows.length * 22), left = 44, right = width - 23, top = 17, bottom = 185
  const step = (right - left) / Math.max(summary.rows.length, 1)
  const x = i => left + (i + .5) * step
  const y = value => bottom - value / scale.max * (bottom - top)
  const tickEvery = Math.max(1, Math.ceil(88 / step))
  const state = loading ? 'loading' : error ? 'error' : ready.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  const range = summary.rows.length ? `${formatDiagnosisMonth(summary.rows[0].key)} – ${formatDiagnosisMonth(summary.rows.at(-1).key)}` : 'Belum ada periode lengkap'
  return (
    <ChartCard chartId="overview-diagnosis-trend" title="Jumlah catatan menurut waktu diagnosis"
      description="Perbandingan jumlah catatan bertanggal lengkap berdasarkan bulan, tahun, dan status diare."
      className="trend-panel nexa-diagnosis-trend" state={state} errorMessage={error} coverage={diagnosisTrendCoverage(summary)}
      insight={diagnosisTrendInsight(summary.rows)} showMethod showLimitation
      limitation="Grafik menunjukkan jumlah catatan, bukan tren insiden diare pada populasi."
      method="Kelompokkan tanggal DD/MM/YYYY yang valid ke YYYY-MM, lalu hitung Diare dan Tidak Diare secara terpisah. Tanggal hanya bulan, kosong, tidak valid, dan status tidak valid tidak masuk seri. Bulan tanpa catatan valid ditandai N/A; garis terputus pada bulan kosong atau kelompok yang disembunyikan.">
      <div className="nexa-diagnosis-chart">
        <div className="nexa-diagnosis-header"><span>Rentang catatan: {range}</span><div className="nexa-group-legend"><span className="nexa-group-label"><i className="nexa-group-dot diarrhea"/>Diare</span><span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea"/>Tidak Diare</span></div></div>
        <p className="nexa-diagnosis-axis-caption">Jumlah observasi</p>
        <div className="nexa-diagnosis-scroll" tabIndex={0} aria-label="Geser untuk melihat seluruh periode diagnosis">
          <svg viewBox={`0 0 ${width} 239`} style={{ minWidth: `${width}px` }} role="group" aria-label="Grafik garis jumlah catatan bertanggal lengkap menurut bulan dan status">
            {scale.ticks.map(tick => <g key={tick}><line x1={left} x2={right} y1={y(tick)} y2={y(tick)} className="nexa-diagnosis-gridline"/><text x={left - 8} y={y(tick) + 3} textAnchor="end">{count(tick)}</text></g>)}
            {series.map(s => <g key={s.key}>{diagnosisLineSegments(summary.rows, s.key).filter(segment => segment.length > 1).map((segment, i) => <polyline key={i} points={segment.map(p => `${x(p.index)},${y(p.value)}`).join(' ')} stroke={s.color} strokeWidth="2.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>)}</g>)}
            {summary.rows.map((row, i) => <g key={row.key} className="nexa-diagnosis-point" role="button" tabIndex={0} aria-label={describe(row)} onMouseEnter={() => setActive(row.key)} onFocus={() => setActive(row.key)} onClick={() => setActive(row.key)} onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setActive(row.key) } }}>
              <title>{describe(row)}</title>
              {row.state === 'ready' ? series.map(s => <circle key={s.key} cx={x(i)} cy={y(row[s.key])} r="3.5" fill="white" stroke={s.color} strokeWidth="2"/>) : <text x={x(i)} y={bottom - 6} textAnchor="middle" className="nexa-diagnosis-gap">{row.state === 'empty' ? '×' : '—'}</text>}
              <rect x={x(i) - step / 2} y={top - 5} width={step} height={bottom - top + 12} fill="transparent"/>
              {i % tickEvery === 0 && <text x={x(i)} y={bottom + 22} textAnchor="middle">{formatDiagnosisMonth(row.key)}</text>}
            </g>)}
            <text x={(left + right) / 2} y="230" textAnchor="middle">Bulan dan tahun diagnosis</text>
          </svg>
        </div>
        <p className="nexa-diagnosis-axis-caption">× = N/A (tidak ada catatan valid) · — = disembunyikan</p>
        <p className="nexa-diagnosis-detail" aria-live="polite">{selected ? describe(selected) : 'Pilih bulan untuk melihat jumlah kedua status.'}</p>
      </div>
    </ChartCard>
  )
}
