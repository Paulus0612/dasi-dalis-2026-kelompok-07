import FactorStatusChart from './FactorStatusChart'
import { summarizeCookedWater, cookedWaterInsight } from '../../utils/familyHealthDistribution.js'

const cookedLabel = (label) => label === 'Ya' ? 'Air dimasak' : 'Air tidak dimasak'

export default function Analysis13(props) {
  return <FactorStatusChart {...props} chartId="family-water-cooked" title="Pengelolaan air minum dan status diare"
    description="Perbandingan kedua status berdasarkan catatan pemasakan air minum."
    summarize={summarizeCookedWater} getInsight={cookedWaterInsight} labelFor={cookedLabel}
    limitation="Tidak tersedia informasi konsistensi atau teknik pemasakan; perbandingan tidak membuktikan efek kausal." />
}
