SELECT 'Dim_Balita' AS tabel, COUNT(*) AS jumlah_baris FROM Dim_Balita
UNION ALL
SELECT 'Dim_Wilayah', COUNT(*) FROM Dim_Wilayah
UNION ALL
SELECT 'Dim_Waktu', COUNT(*) FROM Dim_Waktu
UNION ALL
SELECT 'Dim_FaktorKesehatan', COUNT(*) FROM Dim_FaktorKesehatan
UNION ALL
SELECT 'Fact_ObservasiBalita', COUNT(*) FROM Fact_ObservasiBalita;

SELECT
    CASE status_diare
        WHEN 1 THEN 'Diare'
        WHEN 0 THEN 'Tidak Diare'
    END AS status,
    COUNT(*) AS jumlah_baris
FROM Fact_ObservasiBalita
GROUP BY status_diare
ORDER BY status_diare DESC;
