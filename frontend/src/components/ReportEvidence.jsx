import { useState } from 'react'
import { formatStatusCount as count, formatStatusPercent as pct } from '../utils/statusDistribution.js'
import { formatReportGap, reportHighestText, REPORT_FACTOR_NOTE } from '../utils/reportEvidence.js'

function FactorRange({ factor }) {
  const { range } = factor
  return (
    <div className="nexa-report-range-row">
      <div className="nexa-report-range-heading">
        <strong>{factor.title}</strong>
        <span>{range ? formatReportGap(range.gap) : 'Belum dapat dibandingkan'}</span>
      </div>
      {range ? <>
        <div className="nexa-report-range-plot" role="img" aria-label={`${factor.title}: ${pct(range.low.percent)} sampai ${pct(range.high.percent)}, selisih ${formatReportGap(range.gap)}`}>
          <div className="nexa-report-range-track">
            <span className="nexa-report-range-line" style={{ left: `${range.low.percent}%`, width: `${range.high.percent - range.low.percent}%` }}/>
            <span className="nexa-report-range-dot low" style={{ left: `${range.low.percent}%` }}/>
            <span className="nexa-report-range-dot high" style={{ left: `${range.high.percent}%` }}/>
          </div>
        </div>
        <div className="nexa-report-range-labels">
          <div><span>Terendah</span><strong>{pct(range.low.percent)}</strong><small>{range.lowLabels.join(' / ')} · {range.lowLabels.length === 1 ? `${count(range.low.diarrhea)}/${count(range.low.n)}` : 'lihat rincian'}</small></div>
          <div><span>Tertinggi</span><strong>{pct(range.high.percent)}</strong><small>{range.highLabels.join(' / ')} · {range.highLabels.length === 1 ? `${count(range.high.diarrhea)}/${count(range.high.n)}` : 'lihat rincian'}</small></div>
        </div>
      </> : <p className="nexa-report-caption">Kategori pembanding belum memenuhi cakupan minimal.</p>}
      <p className="nexa-report-caption">{factor.coverage} {factor.note}</p>
    </div>
  )
}

function FactorDetails({ factor }) {
  return (
    <div className="nexa-report-detail-factor">
      <h4>{factor.title}</h4>
      {factor.rows.length ? <div className="nexa-report-table-wrap"><table className="nexa-report-factor-table">
        <thead><tr><th scope="col">Kategori</th><th scope="col">Diare</th><th scope="col">Tidak Diare</th><th scope="col">n</th><th scope="col">Proporsi Diare</th></tr></thead>
        <tbody>{factor.rows.map(row => <tr key={row.label}>
          <th scope="row">{row.label}{row.state === 'ready' && !row.eligible && <small>Di luar sorotan</small>}</th>
          {row.state === 'ready' ? <><td>{count(row.diarrhea)}</td><td>{count(row.nonDiarrhea)}</td><td>{count(row.n)}</td><td className="nexa-report-rate">{pct(row.percent)}</td></> : <td colSpan={4}>{row.state === 'suppressed' ? 'Disembunyikan' : 'N/A'}</td>}
        </tr>)}</tbody>
      </table></div> : <p className="nexa-report-caption">Belum ada kategori yang dapat ditampilkan.</p>}
      <p className="nexa-report-caption">{factor.coverage} {factor.note}</p>
    </div>
  )
}

export default function ReportEvidence({ evidence }) {
  const [expanded, setExpanded] = useState(false)
  const ranked = [...evidence.factors].sort((a, b) => (b.range?.gap ?? -1) - (a.range?.gap ?? -1) || a.title.localeCompare(b.title, 'id-ID'))
  const winners = evidence.strongest
  const highest = evidence.highest
  const leader = winners.length === 1 ? winners[0] : null
  return (
    <>
      <section className="nexa-report-section nexa-report-evidence" aria-label="Temuan paling menonjol">
        <div className="nexa-report-section-kicker">JAWABAN TUJUAN ANALISIS</div>
        <h3>Faktor yang paling menonjol</h3>
        <p className="nexa-report-caption">Perbandingan deskriptif faktor gizi dan kesehatan keluarga pada cakupan aktif.</p>
        <div className="nexa-report-spotlights">
          <div className="nexa-report-spotlight primary">
            <span>Selisih proporsi terbesar</span>
            <strong>{leader ? leader.title : winners.length ? `${count(winners.length)} faktor setara` : 'Belum ada sorotan'}</strong>
            <div className="nexa-report-spotlight-value">{winners.length ? formatReportGap(winners[0].range.gap) : 'N/A'}</div>
            <p>{leader ? `${leader.range.highLabels.join(' / ')} (${pct(leader.range.high.percent)}) dibanding ${leader.range.lowLabels.join(' / ')} (${pct(leader.range.low.percent)}).` : winners.length ? winners.map(factor => factor.title).join(', ') : 'Belum ada selisih yang menonjol pada kategori pembanding yang memenuhi syarat.'}</p>
          </div>
          <div className="nexa-report-spotlight">
            <span>Proporsi kategori tertinggi</span>
            <strong>{highest.length === 1 ? `${highest[0].factor}: ${highest[0].label}` : highest.length ? `${count(highest.length)} kategori setara` : 'Belum ada sorotan'}</strong>
            <div className="nexa-report-spotlight-value">{pct(evidence.maxRate)}</div>
            <p>{reportHighestText(evidence)}</p>
          </div>
        </div>
        <p className="nexa-report-evidence-rule">Sorotan: minimal {count(evidence.comparisonMin)} status valid per kategori. Hasil bukan bukti sebab-akibat.</p>
      </section>
      <section className="nexa-report-section" aria-label="Rekap faktor gizi dan kesehatan keluarga">
        <h3>Rekap faktor gizi &amp; kesehatan keluarga</h3>
        <p className="nexa-report-caption">Rentang proporsi Diare dari kategori terendah hingga tertinggi; urut menurut selisih. Angka di bawah rentang menunjukkan Diare/n.</p>
        <div className="nexa-report-range-key"><span><i className="low"/> Terendah</span><span><i className="high"/> Tertinggi</span><span>Skala 0–100%</span></div>
        <div className="nexa-report-range-axis" aria-hidden="true">{[0, 25, 50, 75, 100].map(value => <span key={value}>{value}%</span>)}</div>
        <div className="nexa-report-ranges">{ranked.map(factor => <FactorRange key={factor.key} factor={factor}/>)}</div>
        <button type="button" className="nexa-report-detail-toggle" aria-expanded={expanded} aria-controls="nexa-report-category-details" onClick={() => setExpanded(value => !value)}>
          {expanded ? 'Sembunyikan rincian kategori' : 'Lihat rincian seluruh kategori'} <span aria-hidden="true">{expanded ? '−' : '+'}</span>
        </button>
        <div id="nexa-report-category-details" className={`nexa-report-category-details${expanded ? ' is-open' : ''}`}>
          {ranked.map(factor => <FactorDetails key={factor.key} factor={factor}/>)}
        </div>
      </section>
    </>
  )
}

export function ReportConclusion({ evidence }) {
  return (
    <section className="nexa-report-section nexa-report-conclusion">
      <div className="nexa-report-section-kicker">RANGKUMAN PENELITIAN</div>
      <h3>Kesimpulan &amp; tindak lanjut</h3>
      <p>{evidence.conclusion}</p>
      <p>Perlu analisis asosiasi lanjutan dengan mempertimbangkan umur, wilayah, keseimbangan status, dan kualitas pencatatan sebelum menyimpulkan besarnya risiko.</p>
      <small>{REPORT_FACTOR_NOTE}</small>
    </section>
  )
}
