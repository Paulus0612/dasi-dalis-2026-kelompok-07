import Analysis18 from '../components/visualizations/Analysis18'
import Analysis19 from '../components/visualizations/Analysis19'
import Analysis20 from '../components/visualizations/Analysis20'
import Analysis21 from '../components/visualizations/Analysis21'
import '../styles/clinical-charts.css'

export default function ClinicalSymptoms({ records, loading, error }) {
  const props = { records, loading, error }
  return (
    <section className="visual-grid nexa-clinical-grid" aria-label="Analisis gejala dan pemeriksaan">
      <Analysis18 {...props} />
      <Analysis19 {...props} />
      <Analysis20 {...props} />
      <Analysis21 {...props} />
    </section>
  )
}
