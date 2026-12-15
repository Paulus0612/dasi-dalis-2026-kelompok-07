import { useEffect, useState } from 'react'
import { getModelInfo, predict } from '../services/api'

const initialForm = {
  umur_bulan: '',
  jenis_kelamin: '',
  kecamatan: '',
  bb_kg: '',
  tb_cm: '',
  jenis_makanan_dalam_24_jam_terakhir: '',
  frekuensi_makan_dalam_24_jam_terakhir: '',
  sumber_air: '',
  pengelolaan_air_dimasak: '',
  cuci_tangan: '',
  imunisasi_rotavirus: '',
  td: '',
  rr: '',
  suhu: '',
  spo2: '',
}

const fieldGroups = [
  {
    title: 'Profil balita',
    kicker: 'KARAKTERISTIK DASAR',
    fields: [
      { name: 'umur_bulan', label: 'Umur (bulan)', type: 'number', required: true, min: 0, max: 59, step: 1 },
      {
        name: 'jenis_kelamin',
        label: 'Jenis kelamin',
        type: 'select',
        required: true,
        options: ['Laki-laki', 'Perempuan'],
      },
      { name: 'bb_kg', label: 'Berat badan (kg)', type: 'number', required: true, min: 0.1, step: 'any' },
      { name: 'tb_cm', label: 'Panjang/tinggi badan (cm)', type: 'number', required: true, min: 0.1, step: 'any' },
      { name: 'kecamatan', label: 'Kecamatan', type: 'text', optional: true },
    ],
  },
  {
    title: 'Pola makan dan sanitasi',
    kicker: 'ASUPAN DAN LINGKUNGAN',
    fields: [
      { name: 'jenis_makanan_dalam_24_jam_terakhir', label: 'Jenis makanan dalam 24 jam terakhir', type: 'text', required: true },
      { name: 'frekuensi_makan_dalam_24_jam_terakhir', label: 'Frekuensi makan dalam 24 jam terakhir', type: 'number', required: true, min: 0, step: 1 },
      { name: 'sumber_air', label: 'Sumber air', type: 'text', required: true },
      {
        name: 'pengelolaan_air_dimasak',
        label: 'Pengelolaan air (dimasak)',
        type: 'select',
        required: true,
        options: ['Ya', 'Tidak'],
      },
      {
        name: 'cuci_tangan',
        label: 'Cuci tangan',
        type: 'select',
        required: true,
        options: ['Ya', 'Tidak'],
      },
      {
        name: 'imunisasi_rotavirus',
        label: 'Imunisasi rotavirus',
        type: 'select',
        required: true,
        options: ['Sudah', 'Belum', 'Ya', 'Tidak'],
      },
    ],
  },
  {
    title: 'Pengukuran klinis',
    kicker: 'TANDA VITAL',
    fields: [
      { name: 'td', label: 'Tekanan darah (TD)', type: 'text', optional: true, placeholder: 'Contoh: 90/60' },
      { name: 'rr', label: 'Laju napas (RR)', type: 'number', optional: true, min: 0, step: 'any' },
      { name: 'suhu', label: 'Suhu', type: 'number', optional: true, step: 'any' },
      { name: 'spo2', label: 'SpO₂ (%)', type: 'number', optional: true, min: 0, max: 100, step: 'any' },
    ],
  },
]

const metricLabels = [
  ['recall', 'Recall'],
  ['precision', 'Precision'],
  ['f1', 'F1'],
  ['roc_auc', 'ROC-AUC'],
]

function nullableNumber(value) {
  return value === '' ? null : Number(value)
}

function formatMetric(value) {
  return new Intl.NumberFormat('id-ID', {
    style: 'percent',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value)
}

function formatMeanAndDeviation(metric) {
  if (!metric || typeof metric.rata_rata !== 'number' || typeof metric.simpangan_baku !== 'number') {
    return 'Tidak tersedia'
  }
  return `${formatMetric(metric.rata_rata)} ± ${formatMetric(metric.simpangan_baku)}`
}

export function ClassificationModule() {
  const [form, setForm] = useState(initialForm)
  const [prediction, setPrediction] = useState(null)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function updateField(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setPrediction(null)
    setError('')
  }

  async function submitPrediction(event) {
    event.preventDefault()
    setSubmitting(true)
    setPrediction(null)
    setError('')

    const payload = {
      ...form,
      umur_bulan: Number(form.umur_bulan),
      bb_kg: Number(form.bb_kg),
      tb_cm: Number(form.tb_cm),
      frekuensi_makan_dalam_24_jam_terakhir: Number(
        form.frekuensi_makan_dalam_24_jam_terakhir
      ),
      kecamatan: form.kecamatan.trim() || null,
      td: form.td.trim() || null,
      rr: nullableNumber(form.rr),
      suhu: nullableNumber(form.suhu),
      spo2: nullableNumber(form.spo2),
    }

    try {
      setPrediction(await predict(payload))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="panel classification-page">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">MODUL KLASIFIKASI</p>
          <h2>Klasifikasi Status Diare Balita</h2>
          <p>Isi fitur yang digunakan model untuk melihat hasil skrining.</p>
        </div>
      </div>

      <form className="classification-form" onSubmit={submitPrediction}>
        {fieldGroups.map((group, groupIndex) => (
          <section className="classification-section" key={group.title}>
            <div className="classification-heading">
              <span className="classification-number">
                {String(groupIndex + 1).padStart(2, '0')}
              </span>
              <div>
                <p className="panel-kicker">{group.kicker}</p>
                <h3>{group.title}</h3>
              </div>
            </div>

            <div className="classification-grid">
              {group.fields.map((field) => (
                <div className="classification-field" key={field.name}>
                  <label htmlFor={field.name}>
                    {field.label}
                    {field.optional && <span className="field-optional">Opsional</span>}
                  </label>
                  {field.type === 'select' ? (
                    <select
                      id={field.name}
                      name={field.name}
                      value={form[field.name]}
                      onChange={updateField}
                      required={field.required}
                    >
                      <option value="" disabled>Pilih {field.label.toLowerCase()}</option>
                      {field.options.map((option) => (
                        <option key={option} value={option}>{option}</option>
                      ))}
                    </select>
                  ) : (
                    <input
                      id={field.name}
                      name={field.name}
                      type={field.type}
                      value={form[field.name]}
                      onChange={updateField}
                      required={field.required}
                      min={field.min}
                      max={field.max}
                      step={field.step}
                      placeholder={field.placeholder || ''}
                      inputMode={field.type === 'number' ? 'decimal' : undefined}
                    />
                  )}
                </div>
              ))}
            </div>
          </section>
        ))}

        <section className="classification-result" aria-labelledby="prediction-heading">
          <div className="classification-heading">
            <span className="classification-number">04</span>
            <div>
              <p className="panel-kicker">OUTPUT MODEL</p>
              <h3 id="prediction-heading">Prediksi status</h3>
            </div>
          </div>

          <div className="classification-result-content" aria-live="polite" aria-busy={submitting}>
            {submitting && <p role="status">Mengirim data ke model untuk diprediksi...</p>}
            {error && <p className="api-error" role="alert">{error}</p>}
            {!submitting && !error && !prediction && (
              <p className="api-empty-state">Hasil prediksi akan tampil di sini setelah formulir dikirim.</p>
            )}
            {prediction && (
              <div className="prediction-output" role="status">
                <div>
                  <span>Peluang diare</span>
                  <strong>{formatMetric(prediction.peluang_diare)}</strong>
                </div>
                <div>
                  <span>Kelas</span>
                  <strong>{prediction.kelas}</strong>
                </div>
                <p>{prediction.catatan}</p>
              </div>
            )}
          </div>

          <button className="classification-submit" type="submit" disabled={submitting}>
            {submitting ? 'Memproses prediksi...' : 'Prediksi status'}
          </button>
        </section>
      </form>

      <div className="classification-disclaimer">
        <strong>Catatan penggunaan</strong>
        <p>Alat bantu skrining, bukan diagnosis.</p>
      </div>
    </section>
  )
}

export function EvaluationModule() {
  const [modelInfo, setModelInfo] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getModelInfo()
      .then((result) => {
        if (active) setModelInfo(result)
      })
      .catch((requestError) => {
        if (active) setError(requestError.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  const classMetrics = ['Diare', 'Tidak Diare']
  const hasMetrics = classMetrics.some((label) => modelInfo?.metrik?.[label])

  return (
    <section className="panel evaluation-page">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">EVALUASI MODEL</p>
          <h2>Evaluasi Model</h2>
          <p>Metrik validasi dibaca dari service model.</p>
        </div>
      </div>

      {loading && <p className="api-state" role="status">Memuat informasi dan metrik model...</p>}
      {error && <p className="api-error" role="alert">{error}</p>}
      {!loading && !error && !modelInfo && (
        <p className="api-empty-state" role="status">Informasi model belum tersedia.</p>
      )}
      {!loading && !error && modelInfo && !hasMetrics && (
        <p className="api-empty-state" role="status">Model belum menyediakan metrik evaluasi.</p>
      )}
      {!loading && !error && modelInfo && hasMetrics && (
        <>
          <section className="evaluation-status-card">
            <div className="evaluation-status-top">
              <div>
                <p className="panel-kicker">MODEL AKTIF</p>
                <h3>{modelInfo.nama_model}</h3>
              </div>
              <span className="evaluation-status-badge">Tersedia</span>
            </div>
            <p>
              F1 macro: {formatMeanAndDeviation(modelInfo.metrik?.f1_macro)}
            </p>
          </section>

          <section className="evaluation-section">
            <div className="evaluation-heading">
              <div>
                <p className="panel-kicker">PERFORMA PER KELAS</p>
                <h3>Metrik validasi</h3>
              </div>
            </div>

            <div className="evaluation-table-wrap">
              <table className="evaluation-comparison api-metrics-table">
                <thead>
                  <tr>
                    <th scope="col">Kelas</th>
                    {metricLabels.map(([, label]) => <th scope="col" key={label}>{label}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {classMetrics.map((label) => (
                    <tr key={label}>
                      <th scope="row">{label}</th>
                      {metricLabels.map(([key]) => (
                        <td key={key}>
                          {formatMeanAndDeviation(modelInfo.metrik?.[label]?.[key])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="evaluation-footnote">
              Setiap nilai ditampilkan sebagai rata-rata ± simpangan baku dari validasi silang.
            </p>
          </section>
        </>
      )}
    </section>
  )
}
