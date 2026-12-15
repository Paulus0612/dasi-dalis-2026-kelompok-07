import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeStoolMatrix, stoolMatrixInsight } from '../../utils/clinicalAdvanced.js'
import { formatStatusCount as count } from '../../utils/statusDistribution.js'

function heatTextColor(strength) {
  const alpha = .12 + .88 * strength
  const linear = channel => {
    const s = (255 * (1 - alpha) + channel * alpha) / 255
    return s <= .04045 ? s / 12.92 : ((s + .055) / 1.055) ** 2.4
  }
  const luminance = .2126 * linear(62) + .7152 * linear(99) + .0722 * linear(155)
  return luminance > .179 ? '#000' : '#fff'
}

function describe(cell) {
  const name = `${cell.shape} · BAB ${cell.frequency} kali`
  if (cell.state === 'suppressed') return `${name}: disembunyikan.`
  if (cell.state === 'empty') return `${name}: tidak ada catatan valid.`
  return `${name} · n = ${count(cell.n)} · Diare ${count(cell.diarrhea)} · Tidak Diare ${count(cell.nonDiarrhea)}`
}

export default function Analysis20({ records, loading, error }) {
  const summary = useMemo(() => summarizeStoolMatrix(records), [records])
  const [active, setActive] = useState(null)
  const selected = summary.cells.find(cell => cell.key === active)
  const max = Math.max(1, ...summary.cells.filter(cell => cell.state === 'ready').map(cell => cell.n))
  const coverage = `${count(summary.displayed)} dari ${count(summary.total)} catatan ditampilkan. Variabel kosong: ${count(summary.missingFactor)}; tidak valid: ${count(summary.invalidFactor)}. Status kosong: ${count(summary.missingStatus)}; tidak valid: ${count(summary.invalidStatus)}.${summary.suppressed ? ` ${summary.suppressed} sel disembunyikan.` : ''}`
  const state = loading ? 'loading' : error ? 'error' : summary.cells.some(cell => cell.state === 'ready') ? 'ready' : summary.suppressed ? 'suppressed' : 'empty'
  return (
    <ChartCard chartId="clinical-stool-matrix" title="Bentuk feses dan frekuensi BAB"
      description="Jumlah catatan berdasarkan kombinasi bentuk feses dan frekuensi BAB dalam 24 jam terakhir."
      state={state} errorMessage={error} coverage={coverage} insight={stoolMatrixInsight(summary)}
      limitation="Kombinasi gejala bersifat deskriptif, bukan validasi diagnosis klinis atau fitur model risiko.">
      <div className="nexa-clinical-chart">
        <p className="nexa-clinical-axis-caption">Frekuensi BAB (kali)</p>
        <div className="nexa-stool-heat-scroll" tabIndex={0} aria-label="Geser untuk melihat seluruh kombinasi">
          <table className="nexa-stool-heat-table" style={{ minWidth: `${112 + summary.frequencies.length * 52}px` }} aria-label="Heatmap jumlah catatan menurut bentuk feses dan frekuensi BAB">
            <thead><tr><th scope="col">Bentuk feses</th>{summary.frequencies.map(frequency => <th key={frequency} scope="col">{frequency}</th>)}</tr></thead>
            <tbody>{summary.shapes.map(shape => <tr key={shape}><th scope="row">{shape}</th>{summary.cells.filter(cell => cell.shape === shape).map(cell => {
              const strength = cell.state === 'ready' ? cell.n / max : 0
              return <td key={cell.key}><button type="button" className={`nexa-stool-heat-cell ${cell.state}`} title={describe(cell)} aria-label={describe(cell)} aria-pressed={active === cell.key}
                style={cell.state === 'ready' ? { backgroundColor: `rgba(62, 99, 155, ${.12 + .88 * strength})`, color: heatTextColor(strength) } : undefined}
                onMouseEnter={() => setActive(cell.key)} onFocus={() => setActive(cell.key)} onClick={() => setActive(cell.key)}>{cell.state === 'suppressed' ? '—' : count(cell.n)}</button></td>
            })}</tr>)}</tbody>
          </table>
        </div>
        <div className="nexa-stool-heat-legend"><span>0</span><i aria-hidden="true"/><span>{count(max)} catatan</span></div>
        {summary.suppressed > 0 && <p className="nexa-clinical-axis-caption">— = kelompok disembunyikan</p>}
        <p className="nexa-clinical-detail" aria-live="polite">{selected ? describe(selected) : 'Pilih sel untuk melihat jumlah kedua status.'}</p>
      </div>
    </ChartCard>
  )
}
