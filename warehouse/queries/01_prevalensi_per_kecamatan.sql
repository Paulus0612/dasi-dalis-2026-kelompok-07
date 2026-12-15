-- KPI: prevalensi diare per kecamatan = observasi Diare / seluruh observasi.
-- Surrogate-key join menghubungkan fakta ke dimensi wilayah.
SELECT
    COALESCE(w.kecamatan, 'Tidak diketahui') AS kecamatan,
    COUNT(*) AS jumlah_observasi,
    SUM(f.status_diare) AS jumlah_diare,
    ROUND(100.0 * SUM(f.status_diare) / COUNT(*), 2) AS prevalensi_diare_persen
FROM Fact_ObservasiBalita AS f
JOIN Dim_Wilayah AS w ON w.wilayah_key = f.wilayah_key
GROUP BY w.kecamatan
ORDER BY prevalensi_diare_persen DESC, jumlah_observasi DESC;
