import { useMemo } from 'react'
import ChartCard from '../ChartCard'
import StatusGroupBars from './StatusGroupBars'
import { getProfileCoverage, getLargestGroupInsight, summarizeCountyStatus } from '../../utils/profileDistribution.js'
import '../../styles/profile-charts.css'

export default function Analysis04({ records, loading, error }) {
  const summary = useMemo(() => summarizeCountyStatus(records), [records])
  return (
    <ChartCard chartId="profile-county" title="Sebaran observasi per kabupaten"
      description="Jumlah catatan Diare dan Tidak Diare berdasarkan kabupaten tercatat."
      state={loading ? 'loading' : error ? 'error' : summary.total ? 'ready' : 'empty'} errorMessage={error}
      coverage={getProfileCoverage(summary)} insight={getLargestGroupInsight(summary.rows, 'kabupaten')}
      limitation="Nama wilayah belum diverifikasi. Jumlah catatan bukan ukuran risiko atau prevalensi wilayah."
      method="Panjang batang menunjukkan jumlah status valid pada setiap kabupaten. Persentase pada label menggunakan penyebut status valid kabupaten tersebut; tooltip juga menampilkan pangsa kabupaten dari seluruh status valid. Kabupaten kosong tampil sebagai Belum diketahui.">
      <StatusGroupBars rows={summary.rows} mode="count" />
    </ChartCard>
  )
}
