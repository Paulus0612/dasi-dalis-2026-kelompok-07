import { ANALYTICS_AGE_GROUPS, AGE_60_LABEL, countActiveAnalyticsFilters } from '../utils/analyticsFilters'

function FilterField({ label, value, options, onChange }) {
  return (
    <label className="filter-control">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </label>
  )
}

const toOptions = (values) => values.map((value) => ({ value, label: value }))
const periodOptions = toOptions(['Semua data', '30 hari', '6 bulan', '12 bulan'])
const ageOptions = toOptions(['Semua kelompok', ...ANALYTICS_AGE_GROUPS])
const sexOptions = [
  { value: 'Semua', label: 'Semua jenis kelamin' },
  { value: 'L', label: 'Laki-laki' },
  { value: 'P', label: 'Perempuan' },
  { value: 'Tidak diketahui', label: 'Tidak diketahui' },
]

export function FilterPanel({ title, activeCount, search, searchLabel, onSearchChange, onReset, className = '', children }) {
  return (
    <section className={`global-filters nexa-filter-bar ${className}`} aria-label={title}>
      <div className="nexa-filter-header">
        <div>
          <h2>{title}</h2>
          <p>{activeCount ? `${activeCount} filter aktif` : 'Tidak ada filter aktif'}</p>
        </div>
        <div className="nexa-filter-actions">
          <label className="nexa-filter-search">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <circle cx="11" cy="11" r="7" />
              <path d="m16 16 4 4" />
            </svg>
            <input
              type="search"
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder={`${searchLabel}...`}
              aria-label={searchLabel}
            />
          </label>
          <button type="button" className="nexa-filter-reset" onClick={onReset} disabled={!activeCount}>
            Reset filter
          </button>
        </div>
      </div>
      {children}
    </section>
  )
}

export default function FilterBar({ filters, countyOptions, districtOptions, onChange, onReset }) {
  return (
    <FilterPanel
      title="Filter analisis"
      activeCount={countActiveAnalyticsFilters(filters)}
      search={filters.search}
      searchLabel="Cari kabupaten atau kecamatan"
      onSearchChange={(value) => onChange('search', value)}
      onReset={onReset}
    >
      <FilterField label="Kabupaten" value={filters.county} options={countyOptions}
        onChange={(value) => onChange('county', value)} />
      <FilterField label="Kecamatan" value={filters.district} options={districtOptions}
        onChange={(value) => onChange('district', value)} />
      <FilterField label="Periode diagnosis" value={filters.period} options={periodOptions}
        onChange={(value) => onChange('period', value)} />
      <FilterField label="Kelompok umur" value={filters.ageGroup} options={ageOptions}
        onChange={(value) => onChange('ageGroup', value)} />
      <FilterField label="Jenis kelamin" value={filters.sex} options={sexOptions}
        onChange={(value) => onChange('sex', value)} />
      <p className="nexa-filter-help">
        Kedua status diare tetap disertakan agar perbandingan menggunakan cakupan yang sama.
        {filters.period !== 'Semua data' && ' Periode dihitung dari tanggal diagnosis lengkap terbaru pada dataset.'}
        {filters.ageGroup === AGE_60_LABEL && ' Cakupan umur 60 bulan masih perlu dikonfirmasi.'}
      </p>
    </FilterPanel>
  )
}
