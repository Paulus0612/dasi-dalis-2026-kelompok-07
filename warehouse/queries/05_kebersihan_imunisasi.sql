-- KPI: prevalensi Diare menurut kebiasaan cuci tangan dan status imunisasi rotavirus.
-- Surrogate-key join menghubungkan fakta ke dimensi faktor kesehatan.
SELECT
    COALESCE(k.cuci_tangan, 'Tidak diketahui') AS cuci_tangan,
    COALESCE(k.imunisasi_rotavirus, 'Tidak diketahui') AS imunisasi_rotavirus,
    COUNT(*) AS jumlah_observasi,
    SUM(f.status_diare) AS jumlah_diare,
    ROUND(100.0 * SUM(f.status_diare) / COUNT(*), 2) AS prevalensi_diare_persen
FROM Fact_ObservasiBalita AS f
JOIN Dim_FaktorKesehatan AS k ON k.faktor_key = f.faktor_key
GROUP BY k.cuci_tangan, k.imunisasi_rotavirus
ORDER BY prevalensi_diare_persen DESC, jumlah_observasi DESC;
