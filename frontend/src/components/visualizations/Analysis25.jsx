import { useMemo, useState } from 'react'
import ChartCard from '../ChartCard'
import { summarizeFamilyComparison, familyComparisonInsight } from '../../utils/recordQuality.js'
import { formatStatusCount as count, formatStatusPercent as pct } from '../../utils/statusDistribution.js'

function describe(factor, row) {
  const label = `${factor.title} · ${row.label}`
  if (row.state !== 'ready') return `${label}: ${row.state === 'suppressed' ? 'Disembunyikan' : 'N/A (tidak ada status valid)'}.`
  return `${label}: ${pct(row.percent)} Diare · Diare ${count(row.diarrhea)} · Tidak Diare ${count(row.nonDiarrhea)} · n = ${count(row.n)}.`
}
export default function Analysis25({ records, loading, error }) {
  const factors = useMemo(() => summarizeFamilyComparison(records), [records])
  const [active, setActive] = useState(null)
  const selectedFactor = factors.find(factor => factor.key === active?.factor)
  const selectedRow = selectedFactor?.rows.find(row => row.label === active?.label)
  const state = loading ? 'loading' : error ? 'error' : records.length ? 'ready' : 'empty'
  return (
    <ChartCard chartId="quality-family-comparison" title="Perbandingan proporsi diare pada faktor kesehatan keluarga"
      description="Perbandingan deskriptif menggunakan skala 0–100% yang sama untuk setiap faktor."
      className="nexa-quality-factors" state={state} errorMessage={error}
      coverage="Setiap kategori hanya menghitung status diare yang valid. Jawaban imunisasi mengikuti label sumber."
      insight={familyComparisonInsight(factors)}>
      <div className="nexa-quality-chart">
        <div className="nexa-quality-dot-grid">
          {factors.map(factor => <section className="nexa-quality-dot-panel" key={factor.key} aria-label={factor.title}>
            <h3>{factor.title}</h3>
            <div className="nexa-quality-dot-rows">
              {factor.rows.map(row => {
                const detail = describe(factor, row)
                return <div className="nexa-quality-dot-row" key={row.label}>
                  <div className="nexa-quality-row-label"><strong>{row.label}</strong><small>{row.state === 'ready' ? `n = ${count(row.n)}` : ''}</small></div>
                  <div className="nexa-quality-dot-plot">
                    {row.state === 'ready' ? <>
                      <button type="button" className="nexa-quality-dot" style={{ left: `${row.percent}%` }} title={detail} aria-label={detail} aria-pressed={active?.factor === factor.key && active?.label === row.label} onMouseEnter={() => setActive({ factor: factor.key, label: row.label })} onFocus={() => setActive({ factor: factor.key, label: row.label })} onClick={() => setActive({ factor: factor.key, label: row.label })}/>
                      <span className="nexa-quality-dot-value">{pct(row.percent)}</span>
                    </> : <div className={`nexa-quality-unavailable ${row.state}`}>{row.state === 'suppressed' ? 'Disembunyikan' : 'N/A'}</div>}
                  </div>
                </div>
              })}
            </div>
            <div className="nexa-quality-axis" aria-hidden="true">{[0,25,50,75,100].map(tick => <span key={tick}>{tick}%</span>)}</div>
            <p className="nexa-quality-caption">Proporsi Diare</p>
            <p className="nexa-quality-factor-coverage">{count(factor.displayed)} catatan ditampilkan.{factor.excludedCategory ? ` ${count(factor.excludedCategory)} dengan kategori tidak dikenal.` : ''}{factor.missingFactor || factor.invalidFactor || factor.missingStatus || factor.invalidStatus ? ` Tidak tercakup: faktor kosong ${count(factor.missingFactor)}, tidak valid ${count(factor.invalidFactor)}; status kosong ${count(factor.missingStatus)}, tidak valid ${count(factor.invalidStatus)}.` : ''}{factor.suppressed ? ` ${factor.suppressed} kelompok disembunyikan.` : ''}</p>
          </section>)}
        </div>
        <p className="nexa-quality-detail" aria-live="polite">{selectedRow ? describe(selectedFactor, selectedRow) : 'Pilih titik untuk melihat jumlah Diare, Tidak Diare, dan penyebut.'}</p>
      </div>
    </ChartCard>
  )
}
