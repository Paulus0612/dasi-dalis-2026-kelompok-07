// Wadah grafik bersama. Isi grafik dan narasi dikirim oleh masing-masing analisis.
export default function ChartCard({
  chartId, title, kicker, description, className = '', children, controls,
  coverage, insight, limitation, method, showMethod = false, showLimitation = false,
  state = 'ready', errorMessage,
}) {
  const headingId = `${chartId}-heading`
  const ready = state === 'ready'
  return (
    <article className={`panel nexa-chart-card ${className}`.trim()} aria-labelledby={headingId}
      aria-busy={state === 'loading'}>
      <header className="panel-header">
        <div>
          {kicker && <p className="panel-kicker">{kicker}</p>}
          <h2 id={headingId}>{title}</h2>
          {description && <p className="nexa-chart-description">{description}</p>}
        </div>
      </header>
      {controls}
      {ready ? (
        <div className="nexa-chart-body">{children}</div>
      ) : (
        <div className="nexa-chart-empty" role={state === 'error' ? 'alert' : 'status'}>
          {state === 'loading' && 'Memuat data analisis...'}
          {state === 'error' && (errorMessage || 'Data analisis tidak dapat dimuat.')}
          {state === 'empty' && 'Tidak ada data yang dapat dibandingkan pada cakupan ini.'}
          {state === 'suppressed' && 'Hasil tidak ditampilkan sesuai aturan privasi data.'}
        </div>
      )}
      {(ready || state === 'empty') && coverage && <p className="nexa-chart-coverage">{coverage}</p>}
      {ready && insight && (
        <div className="nexa-chart-insight">
          <h3>Temuan utama</h3>
          <p>{insight}</p>
        </div>
      )}
      {showLimitation && limitation && <p className="nexa-chart-limitation">{limitation}</p>}
      {showMethod && method && (
        <details className="nexa-chart-method">
          <summary>Metode perhitungan</summary>
          <p>{method}</p>
        </details>
      )}
    </article>
  )
}
