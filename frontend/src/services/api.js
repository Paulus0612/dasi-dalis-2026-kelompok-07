const API_BASE_URL = (import.meta.env?.VITE_API_URL || '').trim().replace(/\/+$/, '')

export const DASHBOARD_COLUMNS = {
  'Umur (bulan)': 'ageMonths',
  'Jenis Kelamin': 'sex',
  Kabupaten: 'county',
  Kecamatan: 'district',
  'BB (kg)': 'weightKg',
  'TB (cm)': 'heightCm',
  'Jenis makanan dalam 24 jam terakhir': 'foodType',
  'Frekuensi makan dalam 24 jam terakhir': 'mealFrequency',
  'Sumber Air': 'waterSource',
  'Pengelolaan Air (Dimasak)': 'waterCooked',
  'Cuci tangan': 'handwashing',
  'Imunisasi Rotavirus': 'rotavirus',
  'Frekuensi BAB 24 jam': 'stoolFrequency',
  'Bentuk feses': 'stoolShape',
  'Tgl Diagnosa': 'diagnosisDate',
  TD: 'bloodPressure',
  RR: 'respiratoryRate',
  Suhu: 'temperature',
  SpO2: 'spo2',
  'Status Diare': 'diarrheaStatus',
}

const dashboardFields = Object.values(DASHBOARD_COLUMNS)

async function request(path, options) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options)
  } catch (error) {
    if (options?.signal?.aborted) throw error
    throw new Error('Backend tidak dapat dihubungi. Pastikan layanan Go berjalan dan alamat API benar.')
  }

  if (response.status === 401 && import.meta.env?.VITE_DASHBOARD_LOGIN === 'true') {
    window.location.replace('/login?expired')
    throw new Error('Sesi berakhir. Silakan masuk lagi.')
  }

  const text = await response.text()
  let result = null
  if (text) {
    try {
      result = JSON.parse(text)
    } catch {
      result = text
    }
  }

  if (!response.ok) {
    if (!result && response.status >= 500) {
      throw new Error('Layanan tidak tersedia. Periksa backend Go dan layanan tujuan, lalu coba lagi.')
    }
    const detail = Array.isArray(result?.detail)
      ? result.detail.map((item) => item.msg).join(', ')
      : result?.detail || result?.error || result
    throw new Error(
      `Permintaan ke backend gagal (${response.status})${detail ? `: ${detail}` : '.'}`
    )
  }

  if (!result || typeof result !== 'object') {
    throw new Error('Backend mengirim respons yang tidak dapat dibaca.')
  }
  return result
}

export function predict(data) {
  return request('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export function getModelInfo() {
  return request('/api/model-info')
}

export async function preprocessUpload(file, format, signal) {
  const query = new URLSearchParams({ format })
  const result = await request(`/api/data-management/preprocess?${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: file,
    signal,
  })
  if (!Array.isArray(result.columns) || !Array.isArray(result.rows)) {
    throw new Error('Format hasil preprocessing tidak dapat dibaca.')
  }
  return result
}

export async function loadUpload(file, format, signal) {
  const query = new URLSearchParams({ format })
  const result = await request(`/api/data-management/load?${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: file,
    signal,
  })
  return result
}

export async function getDashboardData(signal) {
  const result = await request('/api/dashboard/data', { signal, cache: 'no-store' })
  if (!Array.isArray(result.records) || result.records.some(record =>
    dashboardFields.some(field => typeof record?.[field] !== 'string')
  )) {
    throw new Error('Format data warehouse tidak sesuai dengan kolom dashboard. Periksa versi backend Go.')
  }
  const records = result.records.map(record => Object.fromEntries(
    dashboardFields.map(field => [field, record[field]]),
  ))
  return { records }
}

export async function getDashboardKPI(filters, signal) {
  const params = new URLSearchParams({
    county: filters.county,
    district: filters.district,
    period: filters.period,
    ageGroup: filters.ageGroup,
    sex: filters.sex,
    search: filters.search.trim(),
  })
  const result = await request(`/api/dashboard/kpi?${params}`, { signal, cache: 'no-store' })
  const { recordCount, uniqueBalita, completeDiagnosisDates, averageAge, averageWeight } = result
  if (![recordCount, uniqueBalita, completeDiagnosisDates].every(value => Number.isInteger(value) && value >= 0)
    || ![averageAge, averageWeight].every(value => value === null || Number.isFinite(value))) {
    throw new Error('Format ringkasan KPI tidak sesuai dengan respons backend Go.')
  }
  return { recordCount, uniqueBalita, completeDiagnosisDates, averageAge, averageWeight }
}
