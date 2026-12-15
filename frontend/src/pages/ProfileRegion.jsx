import Analysis02 from '../components/visualizations/Analysis02'
import Analysis03 from '../components/visualizations/Analysis03'
import Analysis04 from '../components/visualizations/Analysis04'
import Analysis05 from '../components/visualizations/Analysis05'

export default function ProfileRegion({ records, loading, error }) {
  const chartProps = { records, loading, error }
  return (
    <section className="visual-grid nexa-profile-grid" aria-label="Analisis profil dan wilayah">
      <Analysis02 {...chartProps} />
      <Analysis03 {...chartProps} />
      <Analysis04 {...chartProps} />
      <Analysis05 {...chartProps} />
    </section>
  )
}
