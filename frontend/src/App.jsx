
import { useEffect, useMemo, useState } from 'react'
import './App.css'
import './styles/analytics.css'
import './styles/layout.css'
import './styles/analytics-components.css'
import FilterBar, { FilterPanel } from './components/FilterBar'
import DataManagementUpload from './components/DataManagementUpload'
import Analysis01 from './components/visualizations/Analysis01'
import Analysis22 from './components/visualizations/Analysis22'
import ProfileRegion from './pages/ProfileRegion'
import Nutrition from './pages/Nutrition'
import FamilyHealth from './pages/FamilyHealth'
import ClinicalSymptoms from './pages/ClinicalSymptoms'
import RecordQuality from './pages/RecordQuality'
import Reports from './pages/Reports'
import { formatStatusPercent } from './utils/statusDistribution.js'
import {
  ANALYTICS_AGE_GROUPS,
  DEFAULT_ANALYTICS_FILTERS,
  getLocationOptions,
  locationLabel,
  normalizeDiarrheaStatus,
  scopeAnalyticsRecords,
  updateAnalyticsFilters,
} from './utils/analyticsFilters'
import Sidebar from './components/Sidebar'
import { ClassificationModule, EvaluationModule } from './components/ModelModules'
import { DASHBOARD_COLUMNS as KOLOM, getDashboardData, getDashboardKPI } from './services/api'

function columnValue(record, header) {
  return record[KOLOM[header]]
}

const Icon = ({ name, size = 20 }) => {
  const icons = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="2" /><rect x="14" y="3" width="7" height="7" rx="2" /><rect x="3" y="14" width="7" height="7" rx="2" /><rect x="14" y="14" width="7" height="7" rx="2" /></>,
    chart: <><path d="M3 3v18h18" /><path d="M7 16l4-4 3 2 6-7" /></>,
    database: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5" /><path d="M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7" /></>,
    users: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
    nutrition: <><path d="M12 21a8 8 0 0 0 8-8c0-5-8-10-8-10S4 8 4 13a8 8 0 0 0 8 8z" /><path d="M8 14c2 0 4-2 4-5" /></>,
    home: <><path d="M3 11l9-8 9 8" /><path d="M5 10v11h14V10M9 21v-6h6v6" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
    download: <><path d="M12 3v12M7 10l5 5 5-5M5 21h14" /></>,
    model: <><circle cx="12" cy="12" r="3" /><circle cx="5" cy="5" r="2" /><circle cx="19" cy="5" r="2" /><circle cx="5" cy="19" r="2" /><circle cx="19" cy="19" r="2" /><path d="M7 6l3 4M17 6l-3 4M7 18l3-4M17 18l-3-4" /></>,
    report: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8M8 17h5" /></>,
    chevron: <path d="m6 9 6 6 6-6" />,
  }

  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {icons[name]}
    </svg>
  )
}

const dashboardSections = [
  { label: 'Overview', icon: 'grid' },
  { label: 'Profil Balita', displayLabel: 'Profil & Wilayah', icon: 'users' },
  { label: 'Pola Makan', displayLabel: 'Antropometri & Pola Makan', icon: 'nutrition' },
  { label: 'Sanitasi & Tanda Vital', displayLabel: 'Air, Higiene & Imunisasi', icon: 'home' },
  { label: 'Gejala & Pemeriksaan', icon: 'chart' },
  { label: 'Kualitas Pencatatan', icon: 'report' },
  { label: 'Modul Klasifikasi', icon: 'model' },
  { label: 'Evaluasi Model', icon: 'report' },
  { label: 'Tentang Data', icon: 'database' },
]

const analyticsSections = new Set([
  'Overview',
  'Profil Balita',
  'Pola Makan',
  'Sanitasi & Tanda Vital',
  'Gejala & Pemeriksaan',
  'Kualitas Pencatatan',
  'Reports', // Share the analytics filters and layout; not an additional M5 visualization.
])

// Intro for existing analytics routes; no change to their data or navigation.
const analyticsPageCopy = {
  Overview: {
    title: 'Ringkasan Data Diare Balita',
    description: 'Kenali gambaran umum data, komposisi status diare, dan karakteristik observasi sebelum menelusuri analisis lebih lanjut.',
  },
  'Profil Balita': {
    title: 'Profil & Wilayah',
    description: 'Kenali sebaran umur, jenis kelamin, dan wilayah serta komposisi status diare pada catatan yang dipilih.',
  },
  'Pola Makan': {
    title: 'Antropometri & Pola Makan',
    description: 'Telusuri pola berat dan tinggi badan menurut umur serta jenis kelamin, kemudian kenali pola konsumsi yang tercatat.',
  },
  'Sanitasi & Tanda Vital': {
    title: 'Air, Higiene & Imunisasi',
    description: 'Telusuri komposisi status diare berdasarkan sumber dan pengelolaan air serta praktik kesehatan keluarga.',
  },
  'Gejala & Pemeriksaan': {
    title: 'Gejala & Pemeriksaan',
    description: 'Telusuri pola frekuensi BAB, bentuk feses, dan distribusi suhu tubuh pada catatan yang dipilih.',
  },
  'Kualitas Pencatatan': {
    title: 'Kualitas Pencatatan',
    description: 'Tinjau kelengkapan tanggal, nilai kosong, dan cakupan perbandingan faktor kesehatan keluarga.',
  },
  Reports: {
    title: 'Laporan Hasil Analisis',
    description: 'Tinjau ringkasan temuan dan simpan laporan berdasarkan cakupan analisis yang dipilih.',
  },
}

const navItems = [
  { label: 'Dashboard', icon: 'grid', section: 'Overview' },
  { label: 'Data Management', icon: 'database', section: 'Tentang Data' },
  {
    label: 'Data Visualization',
    icon: 'chart',
    submenuId: 'visualization-submenu',
    children: dashboardSections.filter(({ label }) =>
      ['Profil Balita', 'Pola Makan', 'Sanitasi & Tanda Vital', 'Gejala & Pemeriksaan', 'Kualitas Pencatatan'].includes(label)
    ),
  },
  {
    label: 'Prediction',
    icon: 'model',
    submenuId: 'prediction-submenu',
    children: dashboardSections.filter(({ label }) =>
      ['Modul Klasifikasi', 'Evaluasi Model'].includes(label)
    ),
  },
  { label: 'Reports', icon: 'report', section: 'Reports' },
]

function parseDiagnosisDate(value) {
  const match = String(value ?? '').trim().match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
  if (!match) return null

  const [, day, month, year] = match
  const date = new Date(Number(year), Number(month) - 1, Number(day))

  return date.getFullYear() === Number(year)
    && date.getMonth() === Number(month) - 1
    && date.getDate() === Number(day)
    ? date
    : null
}

function percentage(count, total) {
  return total ? count / total * 100 : null
}

function formatAverage(value, unit = '', digits = 1) {
  return value === null
    ? 'Tidak diketahui'
    : `${value.toLocaleString('id-ID', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })}${unit}`
}

function App() {
  const [activeNav, setActiveNav] = useState('Dashboard')
  const [activeDashboardSection, setActiveDashboardSection] = useState('Overview')
  const [expandedMenu, setExpandedMenu] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [legacyPeriod, setPeriod] = useState('Semua data')
  const [legacyCounty, setCounty] = useState('Semua kabupaten')
  const [legacyDistrict, setDistrict] = useState('Semua kecamatan')
  const [legacyAgeGroup, setSelectedAgeGroup] = useState('Semua kelompok')
  const [legacySex, setSelectedSex] = useState('Semua')
  const [legacyStatus, setSelectedDiarrheaStatus] = useState('Semua status')
  const [legacySearch, setSearch] = useState('')
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [reload, setReload] = useState(0)
  const [analyticsFilters, setAnalyticsFilters] = useState(DEFAULT_ANALYTICS_FILTERS)
  const [kpiResult, setKpiResult] = useState(null)

  const overviewPage = activeDashboardSection === 'Overview'
  const reportPage = activeDashboardSection === 'Reports'
  const dataManagementPage = activeDashboardSection === 'Tentang Data'
  const classificationPage = activeDashboardSection === 'Modul Klasifikasi'
  const evaluationPage = activeDashboardSection === 'Evaluasi Model'
  const useRecordFilterPanel = dataManagementPage || classificationPage || evaluationPage
  const analyticsPage = analyticsSections.has(activeDashboardSection)
    ? analyticsPageCopy[activeDashboardSection]
    : null
  const hasFilterPanel = analyticsPage || useRecordFilterPanel

  // Filter analitik dipisahkan dari filter lama agar modul Prediction tetap utuh.
  const period = analyticsPage ? analyticsFilters.period : legacyPeriod
  const county = analyticsPage ? analyticsFilters.county : legacyCounty
  const district = analyticsPage ? analyticsFilters.district : legacyDistrict
  const selectedAgeGroup = analyticsPage ? analyticsFilters.ageGroup : legacyAgeGroup
  const selectedSex = analyticsPage ? analyticsFilters.sex : legacySex
  const search = analyticsPage ? analyticsFilters.search : legacySearch
  const selectedDiarrheaStatus = analyticsPage ? 'Semua status' : legacyStatus
  const hasStatusFilter = selectedDiarrheaStatus !== 'Semua status'
  const dashboardFilters = useMemo(() => ({
    county, district, period, ageGroup: selectedAgeGroup, sex: selectedSex, search,
  }), [county, district, period, selectedAgeGroup, selectedSex, search])
  const needsKPI = overviewPage || dataManagementPage
  const currentKPI = kpiResult?.filters === dashboardFilters && kpiResult.reload === reload ? kpiResult : null
  const kpi = currentKPI?.data
  const kpiError = currentKPI?.error
  const pendingKPI = kpiError ? 'Tidak tersedia' : 'Memuat…'

  function changeAnalyticsFilter(field, value) {
    setAnalyticsFilters((current) => updateAnalyticsFilters(current, field, value))
  }

  function resetAnalyticsFilters() {
    setAnalyticsFilters(DEFAULT_ANALYTICS_FILTERS)
  }

  function resetRecordFilters() {
    setCounty('Semua kabupaten')
    setDistrict('Semua kecamatan')
    setPeriod('Semua data')
    setSelectedAgeGroup('Semua kelompok')
    setSelectedSex('Semua')
    setSelectedDiarrheaStatus('Semua status')
    setSearch('')
  }

  const RecordFilterLayout = useRecordFilterPanel ? FilterPanel : 'div'
  const recordFilterLayoutProps = useRecordFilterPanel ? {
    title: 'Filter data',
    className: 'nexa-data-filter-bar',
    activeCount: [
      county !== 'Semua kabupaten',
      district !== 'Semua kecamatan',
      period !== 'Semua data',
      selectedAgeGroup !== 'Semua kelompok',
      selectedSex !== 'Semua',
      selectedDiarrheaStatus !== 'Semua status',
      search.trim(),
    ].filter(Boolean).length,
    search,
    searchLabel: 'Cari kabupaten atau kecamatan',
    onSearchChange: setSearch,
    onReset: resetRecordFilters,
  } : { className: 'global-filters' }

  function reloadDashboard() {
    setLoading(true)
    setLoadError('')
    setReload(value => value + 1)
  }

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    getDashboardData(signal)
      .then(({ records }) => {
        if (!signal.aborted) setRecords(records)
      })
      .catch((error) => {
        if (signal.aborted) return
        setRecords([])
        setLoadError(error.message)
      })
      .finally(() => {
        if (!signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [reload])

  useEffect(() => {
    if (!needsKPI) return
    const controller = new AbortController()
    const { signal } = controller
    getDashboardKPI(dashboardFilters, signal)
      .then(data => {
        if (!signal.aborted) setKpiResult({ filters: dashboardFilters, reload, data })
      })
      .catch(error => {
        if (!signal.aborted) setKpiResult({ filters: dashboardFilters, reload, error: error.message })
      })
    return () => controller.abort()
  }, [needsKPI, dashboardFilters, reload])

  const districtOptions = useMemo(
    () => getLocationOptions(records, 'district', county),
    [records, county]
  )

  const countyOptions = useMemo(
    () => getLocationOptions(records, 'county'),
    [records]
  )

  const latestDate = useMemo(() => {
    const dates = records
      .map((item) => parseDiagnosisDate(columnValue(item, 'Tgl Diagnosa')))
      .filter(Boolean)

    return dates.length
      ? new Date(Math.max(...dates.map((date) => date.getTime())))
      : null
  }, [records])

  const periodRecords = useMemo(() => {
    if (!records.length) return []
    if (period === 'Semua data') return records
    if (!latestDate) return []

    let startDate

    if (period === '30 hari') {
      startDate = new Date(latestDate)
      startDate.setDate(startDate.getDate() - 30)
    } else {
      startDate = new Date(latestDate)
      startDate.setMonth(startDate.getMonth() - (period === '6 bulan' ? 6 : 12))
    }

    return records.filter((item) => {
      const date = parseDiagnosisDate(columnValue(item, 'Tgl Diagnosa'))
      return date && date >= startDate && date <= latestDate
    })
  }, [records, latestDate, period])

  const scopedRecords = useMemo(
    () => scopeAnalyticsRecords(periodRecords, dashboardFilters),
    [periodRecords, dashboardFilters]
  )

  const filteredRecords = useMemo(
    () => scopedRecords.filter((item) => {
      if (selectedDiarrheaStatus === 'Semua status') return true

      const status = normalizeDiarrheaStatus(columnValue(item, 'Status Diare'))
      return selectedDiarrheaStatus === 'Tidak diketahui'
        ? status === null
        : status === selectedDiarrheaStatus
    }),
    [scopedRecords, selectedDiarrheaStatus]
  )

  const observationCount = needsKPI && !hasStatusFilter && kpi ? kpi.recordCount : filteredRecords.length

  const periodLabel = latestDate
    ? `${latestDate.toLocaleDateString('id-ID', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      })}`
    : 'Tidak diketahui'

  function toggleDesktopSidebar() {
    if (!sidebarCollapsed) setExpandedMenu(null)
    setSidebarCollapsed(!sidebarCollapsed)
  }

  function toggleNavigationGroup(label) {
    if (sidebarCollapsed) {
      setSidebarCollapsed(false)
      setExpandedMenu(label)
      return
    }
    setExpandedMenu((current) => current === label ? null : label)
  }

  function navigateToSection(item, section) {
    const target = section || item.section
    setActiveNav(target ? item.label : 'Dashboard')
    setActiveDashboardSection(target || 'Overview')
    if (!section) setExpandedMenu(null)
    setSidebarOpen(false)
  }

  return (
    <div className={`dashboard-shell nexa-navigation${sidebarCollapsed ? ' nexa-sidebar-collapsed' : ''}${reportPage ? ' nexa-report-view' : ''}`}>
      <Sidebar
        items={navItems}
        Icon={Icon}
        activeNav={activeNav}
        activeSection={activeDashboardSection}
        expandedMenu={expandedMenu}
        open={sidebarOpen}
        collapsed={sidebarCollapsed}
        onToggleCollapsed={toggleDesktopSidebar}
        onToggleGroup={toggleNavigationGroup}
        onNavigate={navigateToSection}
      />

      {sidebarOpen && (
        <button
          className="sidebar-overlay"
          type="button"
          aria-label="Tutup menu"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <main className="main-content">
        <header className={hasFilterPanel ? 'topbar nexa-topbar nexa-analytics-mobilebar' : 'topbar'}>
          <button
            type="button"
            className="menu-button"
            onClick={() => setSidebarOpen(true)}
            aria-label="Buka menu"
            aria-controls="nexa-sidebar"
            aria-expanded={sidebarOpen}
          >
            <span /><span /><span />
          </button>

          {hasFilterPanel ? (
            <span className="nexa-mobile-brand">Nexa Analytics</span>
          ) : (
            <>
              <label className="search-box">
                <Icon name="search" size={18} />
                <input
                  type="search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Cari kabupaten atau kecamatan..."
                  aria-label="Cari kabupaten atau kecamatan"
                />
              </label>
            </>
          )}
        </header>

        <div
            className={
              analyticsSections.has(activeDashboardSection)
                ? 'content nexa-analytics'
                : useRecordFilterPanel ? 'content nexa-data-content' : 'content'
            }
          >
          <div className={useRecordFilterPanel ? 'page-heading nexa-analytics nexa-data-heading' : 'page-heading'}>
            {analyticsPage ? (
              <div className="nexa-page-intro-row">
                <div className="nexa-page-intro">
                  <p className="eyebrow">{reportPage ? 'LAPORAN ANALITIK' : 'DASHBOARD ANALITIK'}</p>
                  <h1>{analyticsPage.title}</h1>
                  <p className="nexa-page-description">{analyticsPage.description}</p>
                </div>
              </div>
            ) : (
              <div>
                <p className="eyebrow">DASHBOARD ANALITIK</p>
                <h1>{activeNav}</h1>
              </div>
            )}

            {analyticsPage ? (
              <FilterBar
                filters={analyticsFilters}
                countyOptions={countyOptions}
                districtOptions={districtOptions}
                onChange={changeAnalyticsFilter}
                onReset={resetAnalyticsFilters}
              />
            ) : (
            <RecordFilterLayout {...recordFilterLayoutProps}>
              <label className="filter-control">
                <span>Kabupaten</span>
                <select
                  value={county}
                  onChange={(event) => {
                    setCounty(event.target.value)
                    setDistrict('Semua kecamatan')
                  }}
                  aria-label="Filter kabupaten"
                >
                  {countyOptions.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>

              <label className="filter-control">
                <span>Kecamatan</span>
                <select
                  value={district}
                  onChange={(event) => setDistrict(event.target.value)}
                  aria-label="Filter kecamatan"
                >
                  {districtOptions.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>

              <label className="filter-control">
                <span>Periode</span>
                <select
                  value={period}
                  onChange={(event) => setPeriod(event.target.value)}
                  aria-label="Rentang waktu"
                >
                  <option>Semua data</option>
                  <option>30 hari</option>
                  <option>6 bulan</option>
                  <option>12 bulan</option>
                </select>
              </label>

              <label className="filter-control">
                <span>Kelompok umur</span>
                <select
                  value={selectedAgeGroup}
                  onChange={(event) => setSelectedAgeGroup(event.target.value)}
                  aria-label="Filter kelompok umur"
                >
                  <option>Semua kelompok</option>
                  {ANALYTICS_AGE_GROUPS.map((option) => (
                    <option key={option}>{option}</option>
                  ))}
                </select>
              </label>

              <label className="filter-control">
                <span>Jenis kelamin</span>
                <select
                  value={selectedSex}
                  onChange={(event) => setSelectedSex(event.target.value)}
                  aria-label="Filter jenis kelamin"
                >
                  <option value="Semua">Semua</option>
                  <option value="L">Laki-laki</option>
                  <option value="P">Perempuan</option>
                  <option>Tidak diketahui</option>
                </select>
              </label>

              <label className="filter-control">
                <span>Status diare</span>
                <select
                  value={selectedDiarrheaStatus}
                  onChange={(event) => setSelectedDiarrheaStatus(event.target.value)}
                  aria-label="Filter status diare"
                >
                  <option>Semua status</option>
                  <option value="Diare">Diare</option>
                  <option value="Tidak Diare">Tidak Diare</option>
                  <option>Tidak diketahui</option>
                </select>
              </label>
            </RecordFilterLayout>
            )}
          </div>

          {hasStatusFilter && (
            <p className="filter-note" role="status">
              Filter status menyaring catatan dan KPI umum; proporsi, distribusi, serta tren
              diare tetap memakai semua catatan dengan status diketahui.
            </p>
          )}

          <div className={`data-warning ${loading ? 'loading' : loadError ? 'failed' : 'connected'}`}>
            <span className="warning-dot" />
            <span role={loadError ? 'alert' : 'status'}>
              {loading
                ? 'Membaca warehouse SQLite…'
                : loadError
                  ? loadError
                  : <>
                    <strong>Warehouse terhubung</strong> · {observationCount.toLocaleString('id-ID')} dari {records.length.toLocaleString('id-ID')} observasi
                    {' · '}{locationLabel(county)}, {locationLabel(district)}
                    {' · '}Diagnosis terbaru {periodLabel}
                  </>}
            </span>
            <button type="button" disabled={loading} onClick={reloadDashboard}>
              {loadError ? 'Coba lagi' : 'Muat ulang data'}
            </button>
          </div>

          {needsKPI && !loading && !loadError && kpiError && (
            <p className="filter-note" role="alert">Ringkasan KPI gagal dimuat. {kpiError}</p>
          )}

          {!reportPage && !loading && !loadError && !records.length && (
            <section className="panel" role="status">
              <h2>Dataset kosong</h2>
              <p>Dataset final berhasil dimuat, tetapi tidak berisi catatan untuk ditampilkan.</p>
            </section>
          )}

          {!reportPage && !loading && !loadError && records.length > 0 && !filteredRecords.length && (
            <section className="panel" role="status">
              <h2>Tidak ada catatan yang cocok</h2>
              <p>{analyticsPage
                ? 'Ubah filter analisis atau gunakan Reset filter untuk menampilkan seluruh catatan.'
                : 'Ubah filter kabupaten, kecamatan, periode, umur, jenis kelamin, atau status diare.'}</p>
            </section>
          )}

          {overviewPage && !loading && !loadError && (
            <>
              <section className="metric-grid" aria-label="Ringkasan indikator utama">
                <article className="metric-card" title="Jumlah seluruh catatan pemeriksaan yang memenuhi filter.">
                  <div className="metric-top">
                    <span className="metric-icon mint"><Icon name="users" /></span>
                    <span className="metric-change positive">Observasi</span>
                  </div>
                  <p>Total Catatan</p>
                  <h2>{kpi ? kpi.recordCount.toLocaleString('id-ID') : pendingKPI}</h2>
                  {kpi && <span className="metric-caption">{kpi.uniqueBalita.toLocaleString('id-ID')} balita unik</span>}
                </article>

                <article className="metric-card" title="Tanggal diagnosis lengkap dan valid pada cakupan filter. Pilihan periode tertentu hanya mencakup catatan bertanggal lengkap.">
                  <div className="metric-top">
                    <span className="metric-icon blue"><Icon name="calendar" /></span>
                    <span className="metric-change neutral">Kelengkapan</span>
                  </div>
                  <p>Kelengkapan Tanggal</p>
                  <h2>{kpi ? formatStatusPercent(percentage(kpi.completeDiagnosisDates, kpi.recordCount)) : pendingKPI}</h2>
                  {kpi && <span className="metric-caption">
                    {kpi.completeDiagnosisDates.toLocaleString('id-ID')} dari {kpi.recordCount.toLocaleString('id-ID')} catatan bertanggal lengkap
                  </span>}
                </article>

                <article className="metric-card" title="Rata-rata usia yang tersedia pada catatan terfilter.">
                  <div className="metric-top">
                    <span className="metric-icon amber"><Icon name="database" /></span>
                    <span className="metric-change neutral">Rata-rata</span>
                  </div>
                  <p>Usia Balita</p>
                  <h2>{kpi ? formatAverage(kpi.averageAge, ' bln') : pendingKPI}</h2>
                  <span className="metric-caption">rata-rata usia balita</span>
                </article>

                <article className="metric-card" title="Rata-rata berat badan yang tersedia pada catatan terfilter.">
                  <div className="metric-top">
                    <span className="metric-icon coral"><Icon name="users" /></span>
                    <span className="metric-change positive">Rata-rata</span>
                  </div>
                  <p>Berat Badan</p>
                  <h2>{kpi ? formatAverage(kpi.averageWeight, ' kg') : pendingKPI}</h2>
                  <span className="metric-caption">rata-rata pengukuran berat</span>
                </article>
              </section>

              <section className="visual-grid nexa-overview-grid">
                <Analysis22 records={scopedRecords} loading={loading} error={loadError} />
                <Analysis01 records={scopedRecords} loading={loading} error={loadError} />
              </section>
            </>
          )}

          {activeDashboardSection === 'Profil Balita' && (
            <ProfileRegion records={scopedRecords} loading={loading} error={loadError} />
          )}

          {activeDashboardSection === 'Pola Makan' && (
            <Nutrition records={scopedRecords} loading={loading} error={loadError} />
          )}

          {activeDashboardSection === 'Sanitasi & Tanda Vital' && (
            <FamilyHealth records={scopedRecords} loading={loading} error={loadError} />
          )}

          {activeDashboardSection === 'Gejala & Pemeriksaan' && (
            <ClinicalSymptoms records={scopedRecords} loading={loading} error={loadError} />
          )}

          {activeDashboardSection === 'Kualitas Pencatatan' && (
            <RecordQuality records={scopedRecords} columns={KOLOM} loading={loading} error={loadError} />
          )}

          {reportPage && (
            <Reports records={scopedRecords} allRecords={records} columns={KOLOM} filters={analyticsFilters}
              loading={loading} error={loadError} Icon={Icon} />
          )}

{classificationPage && <ClassificationModule />}



{evaluationPage && <EvaluationModule />}


{dataManagementPage && <DataManagementUpload />}

{dataManagementPage && !loading && !loadError && (
  <section className="panel data-page">
    <div className="panel-header">
      <div>
        <p className="panel-kicker">INFORMASI DATASET</p>
        <h2>Tentang Data</h2>
        <p>
          Informasi mengenai dataset yang digunakan
          dalam analisis risiko kejadian diare akut pada balita.
        </p>
      </div>
    </div>

    {/* Ringkasan Dataset */}
    <div className="data-section">
      <div className="data-section-heading">
        <div>
          <p className="panel-kicker">GAMBARAN UMUM</p>
          <h3>Ringkasan Dataset</h3>
        </div>
      </div>

      <div className="data-summary-grid">
        <div className="data-stat-card">
          <span>Jumlah catatan terfilter</span>
          <strong>{observationCount.toLocaleString('id-ID')}</strong>
          <small>Catatan dataset</small>
        </div>
        <div className="data-stat-card">
          <span>Balita unik</span>
          <strong>{kpi ? kpi.uniqueBalita.toLocaleString('id-ID') : pendingKPI}</strong>
          <small>{hasStatusFilter ? 'Sebelum filter status diare' : 'Sesuai filter data'}</small>
        </div>
        <div className="data-stat-card">
          <span>Wilayah terpilih</span>
          <strong>{locationLabel(county)}, {locationLabel(district)}</strong>
          <small>Filter kabupaten dan kecamatan</small>
        </div>
        <div className="data-stat-card">
          <span>Periode terpilih</span>
          <strong>{period}</strong>
          <small>Rentang pengamatan</small>
        </div>
        <div className="data-stat-card">
          <span>Diagnosis terbaru</span>
          <strong>{periodLabel}</strong>
          <small>Tgl Diagnosa</small>
        </div>
      </div>
    </div>

    {/* Deskripsi Dataset */}
    <div className="data-info-card">
      <div className="data-info-heading">
        <span className="data-icon">01</span>
        <div>
          <p className="panel-kicker">PENJELASAN</p>
          <h3>Deskripsi Dataset</h3>
        </div>
      </div>
      <p>
        Dataset final memuat identitas dan wilayah balita,
        umur, jenis kelamin, berat, tinggi, jenis dan frekuensi
        makanan, sanitasi, tanda vital, serta status diare.
      </p>
      <p>
        Dashboard merangkum distribusi dan catatan dari kolom
        yang tersedia. Ringkasan ini bersifat deskriptif.
      </p>
    </div>

    {/* Kategori Variabel */}
    <div className="data-section">
      <div className="data-section-heading">
        <div>
          <p className="panel-kicker">STRUKTUR DATA</p>
          <h3>Kategori Variabel</h3>
        </div>
        <span className="data-section-note">Kelompok indikator</span>
      </div>

      <div className="data-category-grid">
        <div className="data-category-card">
          <span>01</span>
          <h4>Profil Balita</h4>
          <p>Usia dan jenis kelamin balita.</p>
        </div>
        <div className="data-category-card">
          <span>02</span>
          <h4>Pola Makan</h4>
          <p>Jenis makanan dan frekuensi makan dalam 24 jam terakhir.</p>
        </div>
        <div className="data-category-card">
          <span>03</span>
          <h4>Kesehatan Balita</h4>
          <p>Status diare, bentuk feses, frekuensi BAB, dan tanda vital yang tersedia.</p>
        </div>
        <div className="data-category-card">
          <span>04</span>
          <h4>Sanitasi Lingkungan</h4>
          <p>Sumber air dan praktik pengelolaan air serta kebersihan lingkungan.</p>
        </div>
        <div className="data-category-card">
          <span>05</span>
          <h4>Sanitasi dan Tanda Vital</h4>
          <p>Sumber dan pengelolaan air, cuci tangan, imunisasi rotavirus, dan tanda vital.</p>
        </div>
      </div>
    </div>

    {/* Kualitas Data */}
    <div className="data-info-card">
      <div className="data-info-heading">
        <span className="data-icon">02</span>
        <div>
          <p className="panel-kicker">PEMERIKSAAN DATA</p>
          <h3>Kualitas dan Pengolahan Data</h3>
        </div>
      </div>
      <p>
        Dashboard membaca dataset final yang telah dibersihkan.
        Nilai kosong ditampilkan sebagai "Tidak diketahui" dan
        tidak diganti dengan angka nol.
      </p>
    </div>

    {/* Sumber Data */}
    <div className="data-source-card">
      <div className="data-info-heading">
        <span className="data-icon">03</span>
        <div>
          <p className="panel-kicker">CATATAN DATASET</p>
          <h3>Sumber dan Keterangan Data</h3>
        </div>
      </div>
      <p>
        Dashboard mengambil data dari tabel fakta dan empat dimensi
        warehouse SQLite melalui API Go.
      </p>
      <p>
        Status diare dibaca dari kolom Status Diare dengan nilai
        Diare dan Tidak Diare. Semua perbandingan tetap bersifat
        deskriptif dan tidak menunjukkan hubungan sebab-akibat.
      </p>
    </div>
  </section>
)}
        </div>
      </main>
    </div>
  )
}

export default App
