import { useEffect, useRef, useState } from 'react'
import { loadUpload, preprocessUpload } from '../services/api.js'
import '../styles/data-management-upload.css'

const formats = ['csv', 'xlsx', 'xls', 'xlsm', 'xlsb']
const maxFileSize = 10 * 1024 * 1024
const pageSize = 20
const numberFormat = new Intl.NumberFormat('id-ID')

function serializeCsvCell(value) {
  const numeric = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(value)
  const formula = /^\s*[=+\-@]/.test(value) || /^[\t\r\n]/.test(value)
  const safeValue = formula && !numeric ? `'${value}` : value
  return `"${safeValue.replaceAll('"', '""')}"`
}

export default function DataManagementUpload() {
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [processing, setProcessing] = useState(false)
  const [loadingWarehouse, setLoadingWarehouse] = useState(false)
  const [warehouseMessage, setWarehouseMessage] = useState('')
  const [page, setPage] = useState(0)
  const request = useRef(null)

  useEffect(() => () => request.current?.abort(), [])

  function selectFile(event) {
    const selected = event.target.files[0]
    setFile(null)
    setResult(null)
    setError('')
    setWarehouseMessage('')
    if (!selected) return
    const format = selected.name.toLowerCase().split('.').pop()
    if (!selected.name.includes('.') || !formats.includes(format)) {
      setError('Pilih file CSV, XLSX, XLS, XLSM, atau XLSB.')
    } else if (selected.size > maxFileSize || selected.size === 0) {
      setError('File harus berisi data dan berukuran maksimal 10 MB.')
    } else {
      setFile({ selected, format })
      return
    }
    event.target.value = ''
  }

  async function runPreprocessing(event) {
    event.preventDefault()
    if (!file || request.current) return

    const controller = new AbortController()
    request.current = controller
    setProcessing(true)
    setResult(null)
    setError('')
    try {
      const payload = await preprocessUpload(file.selected, file.format, controller.signal)
      if (controller.signal.aborted) return
      setPage(0)
      setResult(payload)
      setWarehouseMessage('')
    } catch (err) {
      if (!controller.signal.aborted) setError(err.message)
    } finally {
      request.current = null
      if (!controller.signal.aborted) setProcessing(false)
    }
  }

  function exportCsv() {
    const csv = [result.columns, ...result.rows]
      .map((row) => row.map(serializeCsvCell).join(','))
      .join('\r\n')
    const url = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `${file.selected.name.replace(/\.[^.]+$/, '')}-hasil-preprocessing.csv`
    document.body.append(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  async function loadWarehouse() {
    if (!file || loadingWarehouse || request.current) return

    const controller = new AbortController()
    request.current = controller
    setLoadingWarehouse(true)
    setWarehouseMessage('')
    setError('')
    try {
      const payload = await loadUpload(file.selected, file.format, controller.signal)
      if (!controller.signal.aborted) {
        setWarehouseMessage(payload.message)
      }
    } catch (err) {
      if (!controller.signal.aborted) setError(err.message)
    } finally {
      request.current = null
      if (!controller.signal.aborted) setLoadingWarehouse(false)
    }
  }

  const offset = page * pageSize

  return (
    <section className="data-import" aria-label="Impor dan ekspor dataset">
      <details className="data-import-card">
        <summary className="data-import-toggle">Data Import</summary>
        <form onSubmit={runPreprocessing} className="data-import-form" aria-busy={processing}>
          <p id="data-import-formats" className="data-import-formats">
            Gunakan 21 kolom dataset proyek. Format CSV, XLSX, XLS, XLSM, atau XLSB. Maksimal 10 MB dan 10.000 baris.
          </p>
          <div className="data-import-controls">
            <label className="data-import-field">
              <span>File dataset</span>
              <input type="file" accept={formats.map((format) => `.${format}`).join(',')}
                onChange={selectFile} disabled={processing} aria-describedby="data-import-formats" />
            </label>
            <button type="submit" className="data-import-primary" disabled={!file || processing}>
              {processing ? 'Memproses…' : 'Jalankan preprocessing'}
            </button>
          </div>
          {error && <p className="data-import-error" role="alert">{error}</p>}
          {processing && <p className="data-import-status" role="status">File sedang diunggah dan diproses.</p>}
        </form>
      </details>

      {result && (
        <section className="data-import-results" aria-labelledby="data-import-results-title">
          <div className="data-import-toolbar">
            <div className="data-import-heading">
              <h2 id="data-import-results-title">Hasil preprocessing</h2>
              <p role="status">{numberFormat.format(result.rows.length)} baris · {result.columns.length} kolom</p>
            </div>
            <div>
              <button type="button" onClick={exportCsv}>Ekspor CSV</button>
              <button
                type="button"
                onClick={loadWarehouse}
                disabled={loadingWarehouse}
              >
                {loadingWarehouse ? 'Memuat warehouse...' : 'Muat ke Dashboard'}
              </button>
            </div>
          </div>
          {warehouseMessage && <p className="data-import-status" role="status">{warehouseMessage}</p>}
          <div className="data-import-table" role="region" aria-label="Pratinjau hasil preprocessing" tabIndex={0}>
            <table aria-labelledby="data-import-results-title">
              <thead><tr>{result.columns.map((column) => <th scope="col" key={column}>{column}</th>)}</tr></thead>
              <tbody>
                {result.rows.slice(offset, offset + pageSize).map((row, rowIndex) => (
                  <tr key={offset + rowIndex}>
                    {row.map((value, columnIndex) => <td key={result.columns[columnIndex]}>{value || '—'}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.rows.length > pageSize && (
            <nav className="data-import-pagination" aria-label="Halaman hasil preprocessing">
              <span>Baris {numberFormat.format(offset + 1)}–{numberFormat.format(Math.min(offset + pageSize, result.rows.length))} dari {numberFormat.format(result.rows.length)}</span>
              <div>
                <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>Sebelumnya</button>
                <button type="button" disabled={offset + pageSize >= result.rows.length} onClick={() => setPage(page + 1)}>Berikutnya</button>
              </div>
            </nav>
          )}
        </section>
      )}
    </section>
  )
}
