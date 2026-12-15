import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeFoodHeatmap, foodHeatmapInsight } from '../../utils/nutritionDistribution.js'
import { formatStatusCount, formatStatusPercent } from '../../utils/statusDistribution.js'
import '../../styles/nutrition-charts.css'

export default function Analysis09({ records, loading, error }) {
  const summary = useMemo(() => summarizeFoodHeatmap(records), [records])
  const [active, setActive] = useState(null)
  const selectedRow = summary.rows.find((row) => row.age === active?.age)
  const selectedCell = selectedRow?.cells.find((cell) => cell.food === active?.food)
  const state = loading ? 'loading' : error ? 'error' : summary.rows.length ? 'ready' : 'empty'
  const detail = (row, cell) => cell.hidden ? `${row.age} · ${cell.food} · Disembunyikan` : `${row.age} · ${cell.food} · ${formatStatusCount(cell.count)} dari ${formatStatusCount(row.n)} catatan makanan valid (${formatStatusPercent(cell.percent)})`
  const coverage = `${formatStatusCount(summary.valid)} dari ${formatStatusCount(summary.total)} observasi memiliki umur dan jenis makanan yang dapat digunakan. Makanan kosong: ${summary.missingFood}; umur tidak valid/kosong: ${summary.unknownAge}.${summary.suppressed ? ` ${summary.suppressed} sel disembunyikan.` : ''}`
  return (
    <ChartCard chartId="nutrition-food-age" title="Pola jenis makanan menurut umur"
      description="Proporsi jenis makanan yang tercatat dalam 24 jam terakhir pada setiap kelompok umur."
      className="nexa-nutrition-wide" state={state} errorMessage={error} coverage={coverage}
      insight={foodHeatmapInsight(summary)} limitation="Konsumsi 24 jam tidak membuktikan riwayat ASI eksklusif atau kecukupan gizi.">
      <div className="nexa-nutrition-chart">
        <div className="nexa-heat-scroll" tabIndex={0} role="region" aria-label="Heatmap pola makanan; geser untuk melihat semua kategori">
          <table className="nexa-food-heatmap">
            <thead><tr><th scope="col">Umur (bulan)</th>{summary.categories.map((food) => <th scope="col" key={food}>{food}</th>)}</tr></thead>
            <tbody>{summary.rows.map((row) => <tr key={row.age}><th scope="row">{row.age.replace(' bulan', '').replace(' (perlu konfirmasi)', '')}</th>{row.cells.map((cell) => <td key={cell.food}>
              <button type="button" className={`nexa-heat-cell${cell.hidden ? ' hidden' : ''}`} style={cell.hidden ? undefined : { backgroundColor: `rgba(0, 140, 128, ${.06 + cell.percent / 100 * .88})`, color: cell.percent >= 65 ? '#fff' : '#182b26' }}
                title={detail(row, cell)} aria-label={detail(row, cell)} onMouseEnter={() => setActive({ age: row.age, food: cell.food })} onFocus={() => setActive({ age: row.age, food: cell.food })} onClick={() => setActive({ age: row.age, food: cell.food })}>{cell.hidden ? '—' : formatStatusPercent(cell.percent)}</button>
            </td>)}</tr>)}</tbody>
          </table>
        </div>
        <div className="nexa-heat-legend"><span>0%</span><i/><span>100%</span><span className="nexa-heat-hidden">— Disembunyikan</span></div>
        <p className="nexa-anthro-detail" aria-live="polite">{selectedCell ? detail(selectedRow, selectedCell) : 'Pilih sel untuk melihat jumlah catatan dan penyebut per kelompok umur.'}</p>
      </div>
    </ChartCard>
  )
}
