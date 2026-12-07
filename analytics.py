import pandas as pd
import numpy as np


def klasifikasi_tensi(sys: float, dia: float) -> str:
    """Klasifikasi tekanan darah berdasarkan pedoman AHA/ACC."""
    if sys >= 180 or dia >= 120:
        return "Krisis Hipertensi"
    elif sys >= 140 or dia >= 90:
        return "Hipertensi Derajat 2"
    elif (130 <= sys <= 139) or (80 <= dia <= 89):
        return "Hipertensi Derajat 1"
    elif (120 <= sys <= 129) and dia < 80:
        return "Elevated (Pra-Hipertensi)"
    else:
        return "Normal"


def warna_kategori(kategori: str) -> str:
    """Mengembalikan kode warna hex untuk badge/status."""
    mapping = {
        "Normal": "#16a34a",
        "Elevated (Pra-Hipertensi)": "#d97706",
        "Hipertensi Derajat 1": "#ea580c",
        "Hipertensi Derajat 2": "#dc2626",
        "Krisis Hipertensi": "#7f1d1d",
        "Data Minim": "#64748b",
    }
    return mapping.get(kategori, "#475569")


def hitung_metrik_harian(df: pd.DataFrame) -> pd.DataFrame:
    """Menambahkan kolom metrik turunan ke DataFrame log tekanan darah."""
    if df.empty:
        return df

    df = df.copy()
    df["MAP"] = (df["dia"] + (df["sys"] - df["dia"]) / 3.0).round(1)
    df["PP"] = (df["sys"] - df["dia"]).round(1)
    df["RPP"] = (df["sys"] * df["pulse"]).round(0)
    df["Kategori"] = df.apply(lambda r: klasifikasi_tensi(r["sys"], r["dia"]), axis=1)
    return df


def evaluasi_bulanan_pegawai(df_pegawai: pd.DataFrame) -> dict | None:
    """Menghitung statistik bulanan dan menghasilkan narasi rekomendasi otomatis per pegawai."""
    jumlah_ukur = len(df_pegawai)
    if jumlah_ukur == 0:
        return None

    df_calc = hitung_metrik_harian(df_pegawai)

    avg_sys = float(df_calc["sys"].mean())
    avg_dia = float(df_calc["dia"].mean())
    avg_pulse = float(df_calc["pulse"].mean())
    sd_sys = float(df_calc["sys"].std()) if jumlah_ukur > 1 else 0.0
    cv_sys = (sd_sys / avg_sys * 100.0) if avg_sys > 0 else 0.0

    avg_map = float(df_calc["MAP"].mean())
    avg_pp = float(df_calc["PP"].mean())
    avg_rpp = float(df_calc["RPP"].mean())

    idx_max = df_calc["sys"].idxmax()
    idx_min = df_calc["sys"].idxmin()
    max_tensi = f"{int(df_calc.loc[idx_max, 'sys'])}/{int(df_calc.loc[idx_max, 'dia'])}"
    tgl_max = str(df_calc.loc[idx_max, "tanggal"])
    min_tensi = f"{int(df_calc.loc[idx_min, 'sys'])}/{int(df_calc.loc[idx_min, 'dia'])}"
    tgl_min = str(df_calc.loc[idx_min, "tanggal"])

    kategori_dominan = klasifikasi_tensi(avg_sys, avg_dia)
    jumlah_tinggi = int(((df_calc["sys"] >= 140) | (df_calc["dia"] >= 90)).sum())
    persen_normal = round(float((df_calc["Kategori"] == "Normal").mean() * 100.0), 1)

    # Mesin Rekomendasi Otomatis (Rule-Based Engine)
    rekomendasi = []
    status_tindak_lanjut = "Pertahankan"

    if jumlah_ukur < 5:
        rekomendasi.append(
            f"Frekuensi pemeriksaan bulan ini masih minim ({jumlah_ukur} kali). "
            "Upayakan melakukan pengecekan rutin setiap hari kerja agar pemantauan kesehatan lebih akurat."
        )

    if avg_sys >= 140 or avg_dia >= 90 or jumlah_tinggi >= 3:
        status_tindak_lanjut = "Konsultasi Medis"
        rekomendasi.append(
            "Tercatat tren peningkatan tekanan darah yang konsisten selama sebulan terakhir. "
            "Sangat disarankan untuk berkonsultasi dengan dokter poliklinik kantor atau fasilitas kesehatan terdekat untuk evaluasi medis lebih lanjut."
        )
    elif (130 <= avg_sys <= 139) or (80 <= avg_dia <= 89):
        status_tindak_lanjut = "Pantau Ketat"
        rekomendasi.append(
            "Rata-rata tekanan darah berada pada kategori Hipertensi Derajat 1. "
            "Disarankan mengatur pola makan rendah garam (diet DASH), rutin berolahraga aerobik ringan 30 menit/hari, dan memantau tensi secara berkala."
        )
    elif (120 <= avg_sys <= 129) and avg_dia < 80:
        status_tindak_lanjut = "Edukasi Gaya Hidup"
        rekomendasi.append(
            "Rata-rata tekanan sistolik berada pada zona Elevated (Pra-Hipertensi). "
            "Kurangi konsumsi garam dan kafein berlebih saat jam kerja serta jaga kecukupan waktu tidur malam."
        )
    else:
        rekomendasi.append(
            "Rata-rata tekanan darah Anda berada dalam rentang Normal dan terkendali. "
            "Pertahankan pola istirahat yang cukup, hidrasi harian, dan aktivitas fisik rutin Anda."
        )

    if sd_sys > 12.0:
        if status_tindak_lanjut == "Pertahankan":
            status_tindak_lanjut = "Evaluasi Stres/Istirahat"
        rekomendasi.append(
            f"Tercatat fluktuasi (variabilitas) tekanan darah antarhari yang cukup tinggi (SD Sistolik: {sd_sys:.1f} mmHg). "
            "Pastikan Anda duduk tenang minimal 5 menit sebelum pengukuran dan kelola stres kerja dengan baik."
        )

    if avg_rpp > 10000:
        rekomendasi.append(
            f"Indeks beban kerja jantung (Rate Pressure Product rata-rata: {avg_rpp:,.0f}) terpantau cukup tinggi. "
            "Luangkan waktu jeda peregangan sejenak di tengah kesibukan kerja dan perbanyak minum air putih."
        )

    return {
        "jumlah_ukur": jumlah_ukur,
        "avg_sys": round(avg_sys, 1),
        "avg_dia": round(avg_dia, 1),
        "avg_pulse": round(avg_pulse, 1),
        "sd_sys": round(sd_sys, 1),
        "cv_sys": round(cv_sys, 1),
        "avg_map": round(avg_map, 1),
        "avg_pp": round(avg_pp, 1),
        "avg_rpp": round(avg_rpp, 0),
        "max_tensi": max_tensi,
        "tgl_max": tgl_max,
        "min_tensi": min_tensi,
        "tgl_min": tgl_min,
        "jumlah_tinggi": jumlah_tinggi,
        "persen_normal": persen_normal,
        "kategori": kategori_dominan,
        "status_tindak_lanjut": status_tindak_lanjut,
        "rekomendasi": " ".join(rekomendasi),
    }
