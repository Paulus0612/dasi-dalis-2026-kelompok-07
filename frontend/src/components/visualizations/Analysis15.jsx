import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { HYGIENE_OPTIONS, summarizeHygieneCombinations, hygieneCombinationInsight, hygieneCoverage } from '../../utils/hygieneDistribution.js'
import { formatStatusCount, formatStatusPercent } from '../../utils/statusDistribution.js'

function describe(cell) {
  const context = `Air dimasak: ${cell.water} · Cuci tangan: ${cell.hands}`
  if (cell.state === 'empty') return `${context} · Tidak ada status valid (N/A).`
  if (cell.state === 'suppressed') return `${context} · Disembunyikan.`
  return `${context} · Diare ${formatStatusCount(cell.diarrhea)} · Tidak Diare ${formatStatusCount(cell.nonDiarrhea)} · n = ${formatStatusCount(cell.n)} · ${formatStatusPercent(cell.diarrheaPercent)} Diare.`
}

// Choose black or white for contrast on the alpha-blended coral heatmap.
function heatTextColor(percent) {
  const alpha = .055 + .945 * percent / 100
  const linear = (channel) => {
    const srgb = (255 * (1 - alpha) + channel * alpha) / 255
    return srgb <= .04045 ? srgb / 12.92 : ((srgb + .055) / 1.055) ** 2.4
  }
  const luminance = .2126 * linear(184) + .7152 * linear(63) + .0722 * linear(53)
  return luminance > .179 ? '#000' : '#fff'
}

export default function Analysis15({ records, loading, error }) {
  const summary = useMemo(() => summarizeHygieneCombinations(records), [records])
  const [active, setActive] = useState(null)
  const selected = summary.cells.find((cell) => `${cell.water}:${cell.hands}` === active)
  const state = loading ? 'loading' : error ? 'error' : !records.length ? 'empty' : 'ready'
  return (
    <ChartCard chartId="family-hygiene-combinations" title="Kombinasi praktik higiene"
      description="Proporsi catatan Diare menurut kombinasi pemasakan air dan cuci tangan."
      state={state} errorMessage={error} coverage={hygieneCoverage(summary)}
      insight={hygieneCombinationInsight(summary)} limitation="Perbedaan komposisi tidak menunjukkan interaksi kausal; interpretasi kelompok kecil atau tanpa kelas pembanding terbatas.">
      <div className="nexa-hygiene-matrix">
        <table className="nexa-hygiene-table" aria-label="Heatmap kombinasi pemasakan air dan cuci tangan">
          <thead>
            <tr><th scope="col">Air dimasak</th>{HYGIENE_OPTIONS.map((hands) => <th key={hands} scope="col"><span>Cuci tangan</span><strong>{hands}</strong></th>)}</tr>
          </thead>
          <tbody>{HYGIENE_OPTIONS.map((water) => <tr key={water}>
            <th scope="row">{water}</th>
            {summary.cells.filter((cell) => cell.water === water).map((cell) => {
              const key = `${cell.water}:${cell.hands}`
              const ready = cell.state === 'ready'
              const color = ready ? `rgba(184, 63, 53, ${.055 + .945 * cell.diarrheaPercent / 100})` : undefined
              return <td key={key}>
                <button type="button" className={`nexa-hygiene-cell ${cell.state}`} style={ready ? { backgroundColor: color, color: heatTextColor(cell.diarrheaPercent) } : undefined}
                  title={describe(cell)} aria-label={describe(cell)} aria-pressed={active === key}
                  onMouseEnter={() => setActive(key)} onFocus={() => setActive(key)} onClick={() => setActive(key)}>
                  <strong>{ready ? formatStatusPercent(cell.diarrheaPercent) : cell.state === 'empty' ? 'N/A' : '—'}</strong>
                  {ready ? <><small>n = {formatStatusCount(cell.n)}</small><small>D: {formatStatusCount(cell.diarrhea)} · T: {formatStatusCount(cell.nonDiarrhea)}</small></> : <small>{cell.state === 'empty' ? 'Tidak ada data' : 'Disembunyikan'}</small>}
                </button>
              </td>
            })}
          </tr>)}</tbody>
        </table>
        <div className="nexa-hygiene-legend"><span>0%</span><i aria-hidden="true"/><span>100%</span></div>
        <p className="nexa-group-axis-title">Warna: proporsi Diare · D: Diare · T: Tidak Diare</p>
        <p className="nexa-hygiene-detail" aria-live="polite">{selected ? describe(selected) : 'Pilih sel untuk melihat detail catatan.'}</p>
      </div>
    </ChartCard>
  )
}
