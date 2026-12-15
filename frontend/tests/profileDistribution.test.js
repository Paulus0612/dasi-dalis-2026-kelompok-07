import test from 'node:test'
import assert from 'node:assert/strict'
import { AGE_60_LABEL, DEFAULT_ANALYTICS_FILTERS, scopeAnalyticsRecords } from '../src/utils/analyticsFilters.js'
import { summarizeAgeStatus, summarizeSexStatus, summarizeCountyStatus, getLargestGroupInsight, getSexInsight, getProfileCoverage } from '../src/utils/profileDistribution.js'

const d = 'Diare', t = 'Tidak Diare'
const record = (ageMonths, sex, county, diarrheaStatus) => ({ ageMonths, sex, county, diarrheaStatus })
const sample = [record('0', 'L', 'A', d), record('5', 'L', 'A', t), record('6', 'P', 'B', d), record('11', 'P', 'B', d), record('60', 'P', '', t), record('', '', 'A', ''), record('61', 'X', 'B', 'Unknown')]

test('Analisis 02 mengikuti urutan umur dan memisahkan umur 60 bulan', () => {
  const result = summarizeAgeStatus(sample)
  assert.deepEqual(result.rows.map((row) => row.label), ['0–5 bulan', '6–11 bulan', AGE_60_LABEL, 'Tidak diketahui', 'Tidak valid'])
  assert.deepEqual(result.rows.map((row) => [row.diarrhea, row.nonDiarrhea]), [[1, 1], [2, 0], [0, 1], [0, 0], [0, 0]])
  assert.equal(result.valid, 5)
})
test('Analisis 02 menghitung setiap observasi dan mempertahankan status valid untuk umur yang tidak diketahui', () => {
  const result = summarizeAgeStatus([{ id:'A', ageMonths:'', diarrheaStatus:d }, { id:'A', ageMonths:'', diarrheaStatus:t }])
  assert.equal(result.rows[0].label, 'Tidak diketahui')
  assert.equal(result.rows[0].n, 2)
})
test('Analisis 03 menghitung persentase menggunakan penyebut masing-masing jenis kelamin', () => {
  const result = summarizeSexStatus(sample)
  assert.deepEqual(result.rows.map((r) => r.label), ['Laki-laki', 'Perempuan', 'Belum diketahui', 'Tidak valid'])
  assert.equal(result.rows[0].diarrheaPercent, 50)
  assert.equal(result.rows[1].diarrheaPercent, 200/3)
  assert.equal(result.rows[2].diarrheaPercent, null)
  assert.match(getSexInsight(result), /perempuan lebih tinggi/)
})
test('Analisis 03 membedakan N/A dan 0%', () => {
  const result = summarizeSexStatus([record(12, 'laki-laki', 'A', d)])
  assert.deepEqual(result.rows.map((r) => [r.diarrheaPercent, r.nonDiarrheaPercent]), [[100, 0], [null, null]])
  assert.match(getSexInsight(result), /belum dapat/)
})
test('Analisis 03 menangani proporsi yang sama meskipun jumlah berbeda', () => {
  const result = summarizeSexStatus([record(1,'L','A',d),record(1,'L','A',t),record(1,'P','A',d),record(1,'P','A',d),record(1,'P','A',t),record(1,'P','A',t)])
  assert.match(getSexInsight(result), /sama pada/)
})
test('Analisis 04 mempertahankan kabupaten tercatat dan kelompok kosong', () => {
  const result = summarizeCountyStatus(sample)
  assert.deepEqual(result.rows.map((r) => r.label), ['A', 'B', 'Belum diketahui'])
  assert.deepEqual(result.rows.map((r) => r.n), [2,2,1])
  assert.equal(result.rows[2].share, 20)
  assert.equal(result.rows[1].invalid, 1)
})
test('Setiap analisis merekonsiliasi status valid, kosong, dan invalid dengan data terfilter', () => {
  for (const summarize of [summarizeAgeStatus, summarizeSexStatus, summarizeCountyStatus]) {
    for (const records of [sample, [], [record('', '', '', 'invalid')]]) {
      const result = summarize(records)
      assert.equal(result.total, records.length)
      assert.equal(result.valid+result.missing+result.invalid,result.total)
      for (const row of result.rows) {
        assert.equal(row.diarrhea+row.nonDiarrhea+row.missing+row.invalid,row.total)
        if (row.n === 0) assert.equal(row.diarrheaPercent,null)
        else assert.ok(Math.abs(row.diarrheaPercent+row.nonDiarrheaPercent-100)<1e-8)
      }
    }
  }
})
test('Perubahan filter kabupaten memengaruhi semua grafik tanpa membuang salah satu status', () => {
  const filtered = scopeAnalyticsRecords(sample, { ...DEFAULT_ANALYTICS_FILTERS, county:'A' })
  for (const summarize of [summarizeAgeStatus, summarizeSexStatus, summarizeCountyStatus]) {
    const result = summarize(filtered)
    assert.equal(result.valid,2)
    assert.equal(result.missing,1)
    assert.equal(result.rows.reduce((n,r)=>n+r.diarrhea,0),1)
    assert.equal(result.rows.reduce((n,r)=>n+r.nonDiarrhea,0),1)
    assert.match(getProfileCoverage(result),/n = 2 status valid dari 3/)
  }
})
test('Storytelling peringkat tidak memilih satu pemenang secara arbitrer ketika seri', () => {
  assert.match(getLargestGroupInsight(summarizeCountyStatus(sample).rows,'kabupaten'), /2 kelompok.*tertinggi yang sama/)
  assert.match(getLargestGroupInsight(summarizeAgeStatus(sample).rows,'umur'), /2 kelompok.*tertinggi yang sama/)
})
test('Storytelling tidak menyimpulkan risiko atau mengarang kelompok jika tidak ada catatan valid', () => {
  assert.match(getLargestGroupInsight(summarizeCountyStatus([]).rows,'kabupaten'), /Belum ada/)
  assert.match(getLargestGroupInsight(summarizeAgeStatus([record('', '', '', d)]).rows,'umur'), /Belum ada/)
})
