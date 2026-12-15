import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { ANTHROPOMETRY_FIELDS, getAnthropometryInsight, getNumericScale, summarizeAnthropometry } from '../../utils/anthropometry.js'
import { formatStatusCount } from '../../utils/statusDistribution.js'
import '../../styles/anthropometry-charts.css'

const number = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 })
const sexLabel = (sex) => sex === 'L' ? 'Laki-laki' : 'Perempuan'
const ticksX = [0, 10, 20, 30, 40, 50, 60]
const left = 54, right = 490, top = 18, bottom = 250
const x = (age) => left + age / 60 * (right - left)

export default function AnthropometryScatter({ chartId, field, records, loading, error }) {
  const [activeKey, setActiveKey] = useState(null)
  const info = ANTHROPOMETRY_FIELDS[field]
  const summary = useMemo(() => summarizeAnthropometry(records, field), [records, field])
  const active = summary.rows.find((row) => row.key === activeKey)
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  const scale = getNumericScale(Math.max(1, ...summary.rows.map((row) => row.q3)))
  const y = (value) => bottom - value / scale.max * (bottom - top)
  const coverage = `${formatStatusCount(summary.displayed)} dari ${formatStatusCount(summary.total)} observasi ditampilkan. Nilai kosong: ${formatStatusCount(summary.missing)}; tidak valid: ${formatStatusCount(summary.invalid)}; profil tidak lengkap/valid: ${formatStatusCount(summary.unknownProfile)}.${summary.suppressed ? ` ${summary.suppressed} kelompok kecil tidak ditampilkan.` : ''} Flag IQR (statistik): ${formatStatusCount(summary.flagged)}.`
  const detail = (row) => `Umur ${row.age} bulan · ${sexLabel(row.sex)} · n = ${row.n} · Median ${number.format(row.median)} ${info.unit} · Q1–Q3: ${number.format(row.q1)}–${number.format(row.q3)} ${info.unit}`
  return (
    <ChartCard chartId={chartId} title={`${info.label} menurut umur`}
      description="Median dan rentang kuartil menurut umur serta jenis kelamin."
      className="nexa-anthro-card" state={state} errorMessage={error}
      coverage={coverage} insight={getAnthropometryInsight(summary.rows, info.label)}
      limitation={`${info.label} mentah bukan klasifikasi status gizi. Flag IQR hanya penanda statistik; umur 60 bulan perlu konfirmasi.`}>
      <div className="nexa-anthro-chart">
        <div className="nexa-anthro-legend">
          <span><i className="nexa-sex-mark male" />Laki-laki</span>
          <span><i className="nexa-sex-mark female" />Perempuan</span>
          <span>Titik: median · Garis: Q1–Q3</span>
        </div>
        <div className="nexa-anthro-scroll">
          <svg viewBox="0 0 520 292" role="group" aria-label={`${info.label} median menurut umur dan jenis kelamin`}>
            {scale.ticks.map((tick) => <g key={tick}><line className="nexa-anthro-gridline" x1={left} x2={right} y1={y(tick)} y2={y(tick)} /><text x={left - 9} y={y(tick) + 4} textAnchor="end">{number.format(tick)}</text></g>)}
            <line className="nexa-anthro-axisline" x1={left} x2={left} y1={top} y2={bottom} />
            <line className="nexa-anthro-axisline" x1={left} x2={right} y1={bottom} y2={bottom} />
            {ticksX.map((age) => <text key={age} x={x(age)} y={bottom + 17} textAnchor="middle">{age}</text>)}
            <text x={(left + right) / 2} y={285} textAnchor="middle">Umur (bulan)</text>
            <text transform="translate(13 134) rotate(-90)" textAnchor="middle">{info.label} ({info.unit})</text>
            {summary.rows.map((row) => (
              <g key={row.key} className={`nexa-anthro-point ${row.sex === 'L' ? 'male' : 'female'}`}
                tabIndex={0} role="button" aria-label={detail(row)}
                onMouseEnter={() => setActiveKey(row.key)} onFocus={() => setActiveKey(row.key)}
                onClick={() => setActiveKey(row.key)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); setActiveKey(row.key) } }}>
                <title>{detail(row)}</title>
                <line x1={x(row.age)} x2={x(row.age)} y1={y(row.q1)} y2={y(row.q3)} strokeWidth="2" opacity=".72" />
                {[row.q1, row.q3].map((v, i) => <line key={i} x1={x(row.age) - 3} x2={x(row.age) + 3} y1={y(v)} y2={y(v)} strokeWidth="1.4" />)}
                {row.sex === 'L' ? <circle className="nexa-anthro-median-ring" cx={x(row.age)} cy={y(row.median)} r="5.5" /> : <rect x={x(row.age) - 2.8} y={y(row.median) - 2.8} width="5.6" height="5.6" transform={`rotate(45 ${x(row.age)} ${y(row.median)})`} />}
                <circle cx={x(row.age)} cy={y(row.median)} r="8" className="nexa-anthro-hit" />
              </g>
            ))}
          </svg>
        </div>
        <div className="nexa-anthro-detail" aria-live="polite">{active ? detail(active) : 'Pilih titik untuk melihat median, kuartil, dan jumlah observasi.'}</div>
      </div>
    </ChartCard>
  )
}
