-- KPI: prevalensi Diare menurut sumber air = observasi Diare / observasi sumber air.
-- Surrogate-key join menghubungkan fakta ke dimensi faktor kesehatan.
SELECT
    COALESCE(k.sumber_air, 'Tidak diketahui') AS sumber_air,
    COUNT(*) AS jumlah_observasi,
    SUM(f.status_diare) AS jumlah_diare,
    ROUND(100.0 * SUM(f.status_diare) / COUNT(*), 2) AS prevalensi_diare_persen
FROM Fact_ObservasiBalita AS f
JOIN Dim_FaktorKesehatan AS k ON k.faktor_key = f.faktor_key
GROUP BY k.sumber_air
ORDER BY prevalensi_diare_persen DESC, jumlah_observasi DESC;
