import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeTemperature, temperatureCoverage, temperatureInsight } from '../../utils/clinicalAdvanced.js'
import { formatStatusCount as count } from '../../utils/statusDistribution.js'

const fmt = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 })
const left = 108, right = 458
const statuses = ['Diare', 'Tidak Diare']
function detail(row) {
  return `${row.status} · n = ${count(row.n)} · Median ${fmt.format(row.median)} · Q1–Q3 ${fmt.format(row.q1)}–${fmt.format(row.q3)} · Whisker ${fmt.format(row.low)}–${fmt.format(row.high)} · Flag IQR: ${count(row.flagged)}`
}
export default function Analysis21({ records, loading, error }) {
  const summary = useMemo(() => summarizeTemperature(records), [records])
  const [active, setActive] = useState(null)
  const selected = summary.rows.find(row => row.status === active)
  const low = summary.rows.length ? Math.min(...summary.rows.map(row => row.low)) : 0
  const high = summary.rows.length ? Math.max(...summary.rows.map(row => row.high)) : 1
  const range = Math.max(high - low, .1)
  const rough = range * 1.16 / 4
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 2.5, 5, 10].map(v => v * magnitude).find(v => v >= rough)
  const min = Math.floor((low - range * .08) / step) * step
  const max = Math.ceil((high + range * .08) / step) * step
  const x = value => left + (value - min) / (max - min) * (right - left)
  const ticks = Array.from({ length: Math.round((max - min) / step) + 1 }, (_, i) => min + i * step)
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  return (
    <ChartCard chartId="clinical-temperature" title="Suhu tubuh menurut status diare"
      description="Distribusi suhu yang tercatat pada kedua status. Satuan suhu belum dikonfirmasi."
      state={state} errorMessage={error} coverage={temperatureCoverage(summary)} insight={temperatureInsight(summary.rows)}
      limitation="Whisker dan flag IQR merupakan penanda statistik, bukan batas klinis. Nilai ekstrem tetap masuk perhitungan kuartil.">
      <div className="nexa-clinical-chart">
        <div className="nexa-clinical-box-scroll" tabIndex={0} aria-label="Grafik box plot suhu">
          <svg viewBox="0 0 480 205" className="nexa-temperature-box" role="group" aria-label="Box plot suhu menurut status diare">
            {ticks.map((tick, i) => <g key={i}><line x1={x(tick)} x2={x(tick)} y1="18" y2="153" className="nexa-advanced-gridline"/><text x={x(tick)} y="171" textAnchor="middle">{fmt.format(tick)}</text></g>)}
            <line x1={left} x2={right} y1="153" y2="153" className="nexa-advanced-axis"/>
            {statuses.map((status, index) => {
              const row = summary.rows.find(item => item.status === status), y = 53 + index * 65
              const color = status === 'Diare' ? 'var(--nexa-diare)' : 'var(--nexa-tidak-diare)'
              return <g key={status}><text x={left - 8} y={y + 4} textAnchor="end">{status}</text>{row ? <g role="button" tabIndex={0} aria-label={detail(row)} className="nexa-advanced-point" onMouseEnter={() => setActive(status)} onFocus={() => setActive(status)} onClick={() => setActive(status)} onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setActive(status) } }}>
                <title>{detail(row)}</title>
                <line x1={x(row.low)} x2={x(row.high)} y1={y} y2={y} stroke={color} strokeWidth="2"/>
                {[row.low, row.high].map((value, i) => <line key={i} x1={x(value)} x2={x(value)} y1={y - 12} y2={y + 12} stroke={color} strokeWidth="2"/>)}
                <rect x={x(row.q1)} y={y - 17} width={Math.max(1, x(row.q3) - x(row.q1))} height="34" fill={color} fillOpacity=".4" stroke={color} strokeWidth="1.5" rx="3"/>
                <line x1={x(row.median)} x2={x(row.median)} y1={y - 17} y2={y + 17} stroke="#192e27" strokeWidth="2.5"/>
                <rect x={x(row.low) - 5} y={y - 21} width={Math.max(12, x(row.high) - x(row.low) + 10)} height="42" fill="transparent"/>
                <text x={left} y={y + 32}>n = {count(row.n)} · Median {fmt.format(row.median)}</text>
              </g> : <text x={(left + right) / 2} y={y + 4} textAnchor="middle">Tidak tersedia</text>}</g>
            })}
            <text x={(left + right) / 2} y="195" textAnchor="middle">Nilai suhu tercatat</text>
          </svg>
        </div>
        <p className="nexa-clinical-axis-caption">Kotak: Q1–Q3 · Garis tengah: median · Whisker: Tukey 1,5 IQR</p>
        <p className="nexa-clinical-axis-caption">Flag IQR: {summary.rows.map(row => `${row.status} ${count(row.flagged)}`).join(' · ')}</p>
        <p className="nexa-clinical-detail" aria-live="polite">{selected ? detail(selected) : 'Pilih kotak untuk melihat rincian distribusi suhu.'}</p>
      </div>
    </ChartCard>
  )
}
