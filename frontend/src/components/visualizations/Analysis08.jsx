import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { ANTHROPOMETRY_FIELDS, getNumericScale } from '../../utils/anthropometry.js'
import { summarizeBoxPlot, boxPlotInsight } from '../../utils/nutritionDistribution.js'
import { formatStatusCount } from '../../utils/statusDistribution.js'
import '../../styles/nutrition-charts.css'

const fmt = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 })
const left = 56, right = 730, top = 18, bottom = 242

export default function Analysis08({ records, loading, error }) {
  const [field, setField] = useState('weightKg')
  const [activeKey, setActiveKey] = useState(null)
  const info = ANTHROPOMETRY_FIELDS[field]
  const summary = useMemo(() => summarizeBoxPlot(records, field), [records, field])
  const groups = [...new Set(summary.rows.map((row) => row.age))]
  const step = (right - left) / Math.max(1, groups.length)
  const gap = Math.min(20, step * .2)
  const half = Math.min(13, gap * .75)
  const x = (row) => left + (groups.indexOf(row.age) + .5) * step + (row.status === 'Diare' ? -gap : gap)
  const scale = getNumericScale(Math.max(1, ...summary.rows.map((row) => Math.max(row.high, row.q3))))
  const y = (value) => bottom - value / scale.max * (bottom - top)
  const active = summary.rows.find((row) => row.key === activeKey)
  const detail = (row) => `${row.age} · ${row.status} · n = ${row.n} · Median ${fmt.format(row.median)} ${info.unit} · Q1–Q3 ${fmt.format(row.q1)}–${fmt.format(row.q3)} · Whisker ${fmt.format(row.low)}–${fmt.format(row.high)} · Flag IQR: ${row.flagged}`
  const coverage = `${formatStatusCount(summary.displayed)} dari ${formatStatusCount(summary.total)} observasi ditampilkan. Nilai kosong: ${summary.missing}; tidak valid: ${summary.invalid}; umur tidak valid/kosong: ${summary.unknownAge}; status tidak valid/kosong: ${summary.unknownStatus}.${summary.suppressed ? ` ${summary.suppressed} kelompok kecil disembunyikan.` : ''}`
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  // Keep selector available even if one of the two measures has no usable groups.
  const controls = (
      <div className="nexa-nutrition-controls" role="group" aria-label="Indikator antropometri">
        <span>Indikator</span>
        {Object.entries(ANTHROPOMETRY_FIELDS).map(([key, item]) => <button key={key} type="button" aria-pressed={field === key} onClick={() => { setField(key); setActiveKey(null) }}>{item.label} ({item.unit})</button>)}
      </div>
  )
  return (
      <ChartCard chartId="nutrition-box" title="Antropometri menurut umur dan status diare"
        description={`Perbandingan distribusi ${info.label.toLowerCase()} (${info.unit}) pada kelompok umur yang sama.`}
        className="nexa-nutrition-wide" controls={controls} state={state} errorMessage={error} coverage={coverage}
        insight={boxPlotInsight(summary.rows, info.unit)}
        limitation="Perbandingan deskriptif, bukan penilaian status gizi WHO. Whisker Tukey 1,5 IQR tidak menghapus nilai dari perhitungan kuartil.">
        <div className="nexa-nutrition-chart">
          <div className="nexa-group-legend"><span className="nexa-group-label"><i className="nexa-group-dot diarrhea" />Diare</span><span className="nexa-group-label"><i className="nexa-group-dot non-diarrhea" />Tidak Diare</span><span>Kotak: Q1–Q3 · Garis tengah: median · Whisker: Tukey 1,5 IQR</span></div>
          <div className="nexa-box-scroll">
            <svg viewBox="0 0 750 306" role="group" aria-label="Box plot antropometri menurut kelompok umur dan status diare">
              {scale.ticks.map((tick) => <g key={tick}><line x1={left} x2={right} y1={y(tick)} y2={y(tick)} className="nexa-box-gridline"/><text x={left - 8} y={y(tick) + 4} textAnchor="end">{fmt.format(tick)}</text></g>)}
              <line x1={left} x2={left} y1={top} y2={bottom} className="nexa-box-axisline"/>
              <line x1={left} x2={right} y1={bottom} y2={bottom} className="nexa-box-axisline"/>
              <text transform="translate(14 135) rotate(-90)" textAnchor="middle">{info.label} ({info.unit})</text>
              {groups.map((age, i) => <text key={age} x={left + (i + .5) * step} y={bottom + 36} textAnchor="middle">{age.replace(' bulan', '').replace(' (perlu konfirmasi)', '')}</text>)}
              <text x={(left + right) / 2} y={300} textAnchor="middle">Kelompok umur (bulan)</text>
              {summary.rows.map((row) => <g key={row.key} className={`nexa-box-point ${row.status === 'Diare' ? 'diarrhea' : 'non-diarrhea'}`} role="button" tabIndex={0} aria-label={detail(row)}
                onMouseEnter={() => setActiveKey(row.key)} onFocus={() => setActiveKey(row.key)} onClick={() => setActiveKey(row.key)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); setActiveKey(row.key) } }}>
                <title>{detail(row)}</title>
                <line x1={x(row)} x2={x(row)} y1={y(row.low)} y2={y(row.high)} strokeWidth="1.5"/>
                {[row.low, row.high].map((v, i) => <line key={i} x1={x(row) - half * .6} x2={x(row) + half * .6} y1={y(v)} y2={y(v)} strokeWidth="1.5"/>)}
                <rect x={x(row) - half} y={y(row.q3)} width={half * 2} height={Math.max(1, y(row.q1) - y(row.q3))} rx="1" fillOpacity=".35" strokeWidth="1.5"/>
                <line x1={x(row) - half} x2={x(row) + half} y1={y(row.median)} y2={y(row.median)} className="nexa-box-median"/>
                <rect x={x(row) - half} y={Math.min(y(row.high), y(row.q3)) - 4} width={half * 2} height={Math.max(12, Math.max(y(row.low), y(row.q1)) - Math.min(y(row.high), y(row.q3)) + 8)} className="nexa-box-hit"/>
                <text x={x(row)} y={bottom + 16} textAnchor="middle" className="nexa-box-n">n={row.n}</text>
              </g>)}
            </svg>
          </div>
          <p className="nexa-anthro-detail" aria-live="polite">{active ? detail(active) : 'Pilih kotak untuk melihat median, kuartil, whisker, dan jumlah catatan.'}</p>
        </div>
      </ChartCard>
  )
}
