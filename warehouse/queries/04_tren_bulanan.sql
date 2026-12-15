-- KPI: jumlah dan prevalensi observasi Diare per bulan diagnosis.
-- Observasi tanpa bulan atau tahun tidak masuk ke tren kalender.
-- Surrogate-key join menghubungkan fakta ke dimensi waktu.
SELECT
    w.tahun,
    w.bulan,
    COUNT(*) AS jumlah_observasi,
    SUM(f.status_diare) AS jumlah_diare,
    ROUND(100.0 * SUM(f.status_diare) / COUNT(*), 2) AS prevalensi_diare_persen
FROM Fact_ObservasiBalita AS f
JOIN Dim_Waktu AS w ON w.waktu_key = f.waktu_key
WHERE w.tahun IS NOT NULL
  AND w.bulan IS NOT NULL
GROUP BY w.tahun, w.bulan
ORDER BY w.tahun, w.bulan;
