import FactorStatusChart from './FactorStatusChart'
import { summarizeMealFrequency, mealFrequencyInsight } from '../../utils/familyHealthDistribution.js'

const mealLabel = (label) => `${label} kali`

export default function Analysis11(props) {
  return <FactorStatusChart {...props} chartId="nutrition-meal-frequency" title="Frekuensi makan dan status diare"
    description="Perbandingan kedua status menurut frekuensi makan dalam 24 jam terakhir."
    summarize={summarizeMealFrequency} getInsight={mealFrequencyInsight} labelFor={mealLabel}
    className="nexa-nutrition-wide"
    limitation="Frekuensi makan tidak menentukan kecukupan gizi dan perbedaan komposisi bukan bukti pengaruh kausal." />
}
