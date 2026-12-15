import Analysis23 from '../components/visualizations/Analysis23'
import Analysis24 from '../components/visualizations/Analysis24'
import Analysis25 from '../components/visualizations/Analysis25'
import '../styles/record-quality.css'

export default function RecordQuality({ records, columns, loading, error }) {
  const props = { records, loading, error }
  return (
    <section className="visual-grid nexa-quality-grid" aria-label="Analisis kualitas pencatatan">
      <Analysis23 {...props} />
      <Analysis24 {...props} columns={columns} />
      <Analysis25 {...props} />
    </section>
  )
}
