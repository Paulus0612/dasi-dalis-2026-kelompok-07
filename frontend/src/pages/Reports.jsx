import { useMemo, useState } from 'react'
import ReportEvidence, { ReportConclusion } from '../components/ReportEvidence'
import { buildDatasetCsv, reportScope, summarizeReport, REPORT_SOURCE, REPORT_NOTE } from '../utils/reportSummary.js'
import '../styles/reports.css'

const dateFormatter = new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'long', year: 'numeric' })

function ReportMetric({ metric }) {
  return (
    <div className={`nexa-report-metric ${metric.key}`}>
      <span>{metric.label}</span>
      <strong className={metric.value === 'Disembunyikan' ? 'nexa-report-hidden-value' : undefined}>{metric.value}</strong>
      <small>{metric.detail}</small>
    </div>
  )
}

export default function Reports({ records, allRecords, columns, filters, loading, error, Icon }) {
  const summary = useMemo(() => summarizeReport(records, columns), [records, columns])
  const scope = useMemo(() => reportScope(filters), [filters])
  const [generatedDate] = useState(() => dateFormatter.format(new Date()))
  const ready = !loading && !error && summary.state === 'ready'

  // Download the complete warehouse dataset currently loaded by App.jsx.
  // The PDF and its preview still follow the active report filters.
  const canDownloadDataset = !loading && !error && allRecords.length > 0

  function downloadDataset() {
    if (!canDownloadDataset) return
    const csv = buildDatasetCsv(allRecords, columns)
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
    const downloadUrl = URL.createObjectURL(blob)
    const filename = 'dataset_warehouse_diare_balita.csv'
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = filename
    document.body.append(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(downloadUrl)
  }

  return (
    <section className="nexa-report-layout" aria-label="Laporan hasil analisis">
      <aside className="nexa-report-tools nexa-report-download-toolbar" aria-label="Pilihan ekspor laporan">
        <div className="nexa-report-tools-card nexa-report-download-card">
          <div className="nexa-report-download-intro">
            <span className="nexa-report-tool-icon"><Icon name="download" size={22} /></span>
            <div>
              <h2>Unduh laporan dan data</h2>
              <p>PDF mengikuti filter aktif. CSV memuat seluruh observasi warehouse tanpa ID balita.</p>
            </div>
          </div>
          <div className="nexa-report-download-actions">
            <button type="button" className="nexa-report-action primary" disabled={!ready} onClick={() => window.print()}>
              <Icon name="report" size={19} /><span><strong>Cetak / simpan PDF</strong><small>Laporan lengkap</small></span><span aria-hidden="true">↗</span>
            </button>
            <button type="button" className="nexa-report-action" disabled={!canDownloadDataset} onClick={downloadDataset}>
              <Icon name="download" size={19} /><span><strong>Ekspor CSV</strong><small>Dataset tanpa ID</small></span><span aria-hidden="true">↓</span>
            </button>
          </div>
          {!ready && <p className="nexa-report-download-status" role="status">{loading ? 'Menunggu data selesai dimuat.' : error ? 'Dataset belum berhasil dimuat.' : !allRecords.length ? 'Warehouse belum berisi observasi.' : 'Ubah atau reset filter untuk membuat PDF. Ekspor CSV tetap memuat seluruh dataset.'}</p>}
          <p className="nexa-report-download-status">CSV warehouse untuk penggunaan internal yang berizin.</p>
        </div>
      </aside>
      <article className="nexa-report-paper" aria-label="Pratinjau laporan">
        <header className="nexa-report-document-header">
          <div className="nexa-report-document-brand">
            <span className="nexa-report-mark" aria-hidden="true">N</span>
            <div><strong>Nexa Analytics</strong><small>Kelompok 07 · Data Analitik &amp; Data Science</small></div>
          </div>
          <span className="nexa-report-document-tag">Laporan internal</span>
        </header>
        <div className="nexa-report-title">
          <p>RINGKASAN EKSEKUTIF</p>
          <h2>Faktor gizi dan kesehatan keluarga pada diare balita</h2>
          <p>Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga</p>
          <div className="nexa-report-date"><Icon name="calendar" size={15} /> {generatedDate}</div>
        </div>
        <section className="nexa-report-scope" aria-label="Cakupan laporan">
          <h3>Cakupan laporan</h3>
          <dl>{scope.map(({ label, value }) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
          {filters?.period && filters.period !== 'Semua data' && <p className="nexa-report-caption">Periode dihitung dari tanggal diagnosis lengkap terbaru pada dataset.</p>}
        </section>
        {ready ? (
          <>
            <section className="nexa-report-section">
              <h3>Gambaran umum dataset</h3>
              <div className="nexa-report-metrics">{summary.metrics.map(metric => <ReportMetric key={metric.key} metric={metric} />)}</div>
            </section>
            <ReportEvidence evidence={summary.evidence} />
            <section className="nexa-report-section">
              <h3>Temuan pendukung</h3>
              <p className="nexa-report-caption">Profil, pola konsumsi, gejala, waktu diagnosis, dan kualitas data memperjelas konteks hasil.</p>
              <div className="nexa-report-findings">
                {summary.findings.map(({ title, text, detail }) => <div key={title}><span className="nexa-report-bullet" aria-hidden="true"/><div><h4>{title}</h4><p>{text}</p><p className="nexa-report-support-detail">{detail}</p></div></div>)}
              </div>
            </section>
            <ReportConclusion evidence={summary.evidence} />
            <footer className="nexa-report-footer">
              <h3>Catatan interpretasi</h3>
              <p>{REPORT_NOTE}</p>
              <small>Sumber: {REPORT_SOURCE}</small>
            </footer>
          </>
        ) : (
          <section className="nexa-report-empty" role={error ? 'alert' : 'status'}>
            <Icon name="report" size={30} />
            <h3>{loading ? 'Memuat ringkasan data' : error ? 'Laporan belum dapat dibuat' : summary.state === 'suppressed' ? 'Cakupan terlalu kecil' : 'Tidak ada catatan pada cakupan ini'}</h3>
            <p>{loading ? 'Ringkasan tersedia setelah dataset berhasil dimuat.' : error ? 'Gunakan tombol Coba lagi setelah sumber data tersedia.' : 'Ubah atau reset filter untuk memperoleh cakupan laporan yang dapat ditampilkan.'}</p>
          </section>
        )}
      </article>
    </section>
  )
}
