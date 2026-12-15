import Analysis12 from '../components/visualizations/Analysis12'
import Analysis13 from '../components/visualizations/Analysis13'
import Analysis14 from '../components/visualizations/Analysis14'
import Analysis15 from '../components/visualizations/Analysis15'
import Analysis16 from '../components/visualizations/Analysis16'
import Analysis17 from '../components/visualizations/Analysis17'
import '../styles/family-health-charts.css'

export default function FamilyHealth({ records, loading, error }) {
  const chartProps = { records, loading, error }
  return (
    <section className="visual-grid nexa-family-grid" aria-label="Analisis air, higiene, dan imunisasi">
      <Analysis12 {...chartProps} />
      <Analysis13 {...chartProps} />
      <Analysis14 {...chartProps} />
      <Analysis15 {...chartProps} />
      <Analysis16 {...chartProps} />
      <Analysis17 {...chartProps} />
    </section>
  )
}
