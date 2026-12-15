import Analysis06 from '../components/visualizations/Analysis06'
import Analysis07 from '../components/visualizations/Analysis07'
import Analysis08 from '../components/visualizations/Analysis08'
import Analysis09 from '../components/visualizations/Analysis09'
import Analysis10 from '../components/visualizations/Analysis10'
import Analysis11 from '../components/visualizations/Analysis11'

export default function Nutrition({ records, loading, error }) {
  const chartProps = { records, loading, error }
  return (
    <section className="visual-grid nexa-nutrition-grid" aria-label="Analisis antropometri dan pola makan">
      <Analysis06 {...chartProps} />
      <Analysis07 {...chartProps} />
      <Analysis08 {...chartProps} />
      <Analysis09 {...chartProps} />
      <Analysis10 {...chartProps} />
      <Analysis11 {...chartProps} />
    </section>
  )
}
