-- KPI: jumlah dan persentase observasi Diare untuk tiap kelompok umur (bulan).
-- Surrogate-key join menghubungkan fakta ke dimensi balita.
SELECT
    CASE
        WHEN f.umur_bulan BETWEEN 0 AND 5 THEN '0-5 bulan'
        WHEN f.umur_bulan BETWEEN 6 AND 11 THEN '6-11 bulan'
        WHEN f.umur_bulan BETWEEN 12 AND 23 THEN '12-23 bulan'
        WHEN f.umur_bulan BETWEEN 24 AND 35 THEN '24-35 bulan'
        WHEN f.umur_bulan BETWEEN 36 AND 59 THEN '36-59 bulan'
        WHEN f.umur_bulan >= 60 THEN '60+ bulan'
        ELSE 'Tidak diketahui'
    END AS kelompok_umur,
    COUNT(*) AS jumlah_observasi,
    SUM(f.status_diare) AS jumlah_diare,
    ROUND(100.0 * SUM(f.status_diare) / COUNT(*), 2) AS prevalensi_diare_persen
FROM Fact_ObservasiBalita AS f
JOIN Dim_Balita AS b ON b.balita_key = f.balita_key
GROUP BY kelompok_umur
ORDER BY
    CASE kelompok_umur
        WHEN '0-5 bulan' THEN 1
        WHEN '6-11 bulan' THEN 2
        WHEN '12-23 bulan' THEN 3
        WHEN '24-35 bulan' THEN 4
        WHEN '36-59 bulan' THEN 5
        WHEN '60+ bulan' THEN 6
        ELSE 7
    END;
