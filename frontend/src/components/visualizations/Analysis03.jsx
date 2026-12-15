import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { getProfileCoverage, getSexInsight, summarizeSexStatus } from '../../utils/profileDistribution.js'
import '../../styles/profile-charts.css'

export default function Analysis03({ records, loading, error }) {
  const summary = useMemo(() => summarizeSexStatus(records), [records])
  return (
    <ChartCard chartId="profile-sex" title="Komposisi status menurut jenis kelamin"
      description="Perbandingan proporsi dalam setiap kelompok jenis kelamin."
      state={loading ? 'loading' : error ? 'error' : summary.total ? 'ready' : 'empty'} errorMessage={error}
      coverage={getProfileCoverage(summary)} insight={getSexInsight(summary)}
      limitation="Perbedaan bersifat deskriptif; umur dan faktor lain belum dikendalikan."
      method="Panjang batang mewakili 100% status valid dalam setiap kelompok jenis kelamin. Proporsi = jumlah status dibagi jumlah Diare dan Tidak Diare dalam kelompok, dikali 100%. Kelompok tanpa status valid ditampilkan N/A. Kategori kosong dan tidak dikenali dipisahkan.">
      <StatusGroupBars rows={summary.rows} mode="percent" />
    </ChartCard>
  )
}
