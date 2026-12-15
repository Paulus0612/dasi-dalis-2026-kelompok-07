import FactorStatusChart from './FactorStatusChart'
import { summarizeWaterSource, waterSourceInsight } from '../../utils/familyHealthDistribution.js'

export default function Analysis12(props) {
  return <FactorStatusChart {...props} chartId="family-water-source" title="Sumber air dan status diare"
    description="Komposisi kedua status berdasarkan jenis sumber air yang tercatat."
    summarize={summarizeWaterSource} getInsight={waterSourceInsight} stacked
    limitation="Jenis sumber air tidak membuktikan keamanan air atau hubungan sebab akibat." />
}
