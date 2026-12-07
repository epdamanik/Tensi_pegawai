import os
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from fpdf import FPDF
from analytics import hitung_metrik_harian


def buat_grafik_tren_bulanan(df_pegawai: pd.DataFrame, nama: str, periode_label: str, chart_path: str) -> str:
    """Membuat grafik tren garis SYS, DIA, dan Pulse selama sebulan dengan pita referensi."""
    df_sorted = df_pegawai.sort_values("tanggal").copy()
    tgl_labels = pd.to_datetime(df_sorted["tanggal"]).dt.strftime("%d/%m")

    fig, ax = plt.subplots(figsize=(8.2, 3.2), dpi=180)

    # Pita referensi zona normal & batas waspada
    ax.axhspan(90, 120, color="#dcfce7", alpha=0.45, label="Zona Optimal SYS (90-120)")
    ax.axhline(120, color="#16a34a", linestyle="--", linewidth=0.9, alpha=0.7)
    ax.axhline(140, color="#dc2626", linestyle=":", linewidth=1.0, alpha=0.8, label="Batas Tinggi SYS (140)")
    ax.axhline(80, color="#2563eb", linestyle="--", linewidth=0.8, alpha=0.6)

    # Plot garis utama
    ax.plot(tgl_labels, df_sorted["sys"], marker="o", markersize=5, linewidth=2, color="#dc2626", label="Sistolik (SYS)")
    ax.plot(tgl_labels, df_sorted["dia"], marker="s", markersize=4.5, linewidth=2, color="#2563eb", label="Diastolik (DIA)")
    ax.plot(tgl_labels, df_sorted["pulse"], marker="^", markersize=4, linewidth=1.3, linestyle="-.", color="#0d9488", label="Nadi (Pulse)")

    ax.set_title(f"Grafik Tren Tekanan Darah Harian - {nama} ({periode_label})", fontsize=10, fontweight="bold", pad=10, color="#0f172a")
    ax.set_ylabel("mmHg / bpm", fontsize=8.5, color="#334155")
    ax.tick_params(axis="x", rotation=45, labelsize=7.5)
    ax.tick_params(axis="y", labelsize=8)
    ax.set_ylim(50, max(165, int(df_sorted["sys"].max()) + 15))
    ax.grid(True, linestyle="--", alpha=0.35, color="#cbd5e1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", fontsize=7, frameon=True, facecolor="white", framealpha=0.9, ncol=2)

    plt.tight_layout()
    plt.savefig(chart_path)
    plt.close(fig)
    return chart_path


class LaporanTensiPDF(FPDF):
    def header(self):
        self.set_fill_color(15, 23, 42)  # Slate 900
        self.rect(0, 0, 210, 26, "F")
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 13)
        self.set_xy(14, 6)
        self.cell(0, 6, "LAPORAN PEMANTAUAN TEKANAN DARAH BULANAN", ln=True)
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(203, 213, 225)
        self.set_x(14)
        self.cell(0, 5, "Unit Kesehatan & Keselamatan Kerja (K3) | Alat Ukur: Omron Digital Blood Pressure Monitor", ln=True)
        self.ln(8)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(100, 116, 139)
        tgl_cetak = datetime.now().strftime("%d %B %Y %H:%M")
        self.cell(0, 6, f"Dokumen Rahasia Medis Internal Pegawai | Dicetak otomatis pada {tgl_cetak}", align="C")


def generate_pdf_pegawai(
    pegawai_info: dict,
    df_pegawai: pd.DataFrame,
    evaluasi: dict,
    periode_label: str,
    output_dir: str = "output_pdf",
) -> str:
    """Mencetak laporan bulanan 1 halaman A4 dalam format PDF untuk satu pegawai."""
    os.makedirs(output_dir, exist_ok=True)
    nip = str(pegawai_info["nip"])
    nama = str(pegawai_info["nama"])
    unit = str(pegawai_info["unit"])

    safe_periode = periode_label.replace(" ", "_")
    chart_path = os.path.join(output_dir, f"temp_chart_{nip}_{safe_periode}.png")
    pdf_path = os.path.join(output_dir, f"Laporan_Tensi_{nip}_{safe_periode}.pdf")

    buat_grafik_tren_bulanan(df_pegawai, nama, periode_label, chart_path)

    pdf = LaporanTensiPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Identitas Pegawai
    pdf.set_y(31)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(14, 31, 182, 22, "FD")

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_xy(18, 34)
    pdf.cell(35, 5.5, "Nama Pegawai", 0, 0)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(65, 5.5, f": {nama}", 0, 0)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(30, 5.5, "Periode Laporan", 0, 0)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(0, 5.5, f": {periode_label}", 0, 1)

    pdf.set_x(18)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(35, 5.5, "NIP / ID", 0, 0)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(65, 5.5, f": {nip}", 0, 0)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(30, 5.5, "Jumlah Cek", 0, 0)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(0, 5.5, f": {evaluasi['jumlah_ukur']} hari kerja", 0, 1)

    pdf.set_x(18)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(35, 5.5, "Unit Kerja", 0, 0)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(65, 5.5, f": {unit}", 0, 0)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(30, 5.5, "Status Dominan", 0, 0)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(0, 5.5, f": {evaluasi['kategori']}", 0, 1)

    # Ringkasan Statistik (4 Kartu Metrik)
    pdf.ln(5)
    y_cards = pdf.get_y()
    card_w = 43
    gap = 3.3
    cards = [
        ("RATA-RATA TENSI", f"{evaluasi['avg_sys']}/{evaluasi['avg_dia']}", "mmHg (Target <120/80)"),
        ("RATA-RATA NADI", f"{evaluasi['avg_pulse']} bpm", f"RPP Beban: {int(evaluasi['avg_rpp']):,}"),
        ("TERTINGGI / TERENDAH", f"{evaluasi['max_tensi']}", f"Terendah: {evaluasi['min_tensi']}"),
        ("MAP & VARIABILITAS", f"{evaluasi['avg_map']} mmHg", f"SD Sistolik: {evaluasi['sd_sys']} mmHg"),
    ]

    for idx, (title, val, sub) in enumerate(cards):
        x_pos = 14 + idx * (card_w + gap)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x_pos, y_cards, card_w, 20, "FD")

        pdf.set_xy(x_pos + 2.5, y_cards + 2)
        pdf.set_font("Helvetica", "B", 6.8)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(card_w - 5, 4, title, ln=True)

        pdf.set_x(x_pos + 2.5)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(card_w - 5, 6.5, val, ln=True)

        pdf.set_x(x_pos + 2.5)
        pdf.set_font("Helvetica", "", 6.8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(card_w - 5, 4, sub, ln=True)

    # Grafik Tren Bulanan
    pdf.set_y(y_cards + 24)
    pdf.image(chart_path, x=14, w=182)

    # Kotak Rekomendasi Kesehatan
    pdf.ln(3)
    y_rec = pdf.get_y()
    is_alert = evaluasi["status_tindak_lanjut"] in ["Konsultasi Medis", "Pantau Ketat"]
    if is_alert:
        pdf.set_fill_color(254, 242, 242)
        pdf.set_draw_color(252, 165, 165)
        title_color = (185, 28, 28)
    else:
        pdf.set_fill_color(240, 253, 244)
        pdf.set_draw_color(134, 239, 172)
        title_color = (21, 128, 61)

    pdf.set_xy(14, y_rec)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(*title_color)
    pdf.cell(182, 7, f"  CATATAN & REKOMENDASI KESEHATAN ({evaluasi['status_tindak_lanjut'].upper()})", border="LTR", ln=True, fill=True)

    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(182, 5, f"  {evaluasi['rekomendasi']}", border="LBR", fill=True)

    # Tabel Log Pengukuran Harian (Maksimal 15 baris terakhir agar muat 1 halaman A4)
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(14)
    pdf.cell(0, 6, "Rincian Log Pengukuran Bulan Ini:", ln=True)

    df_log = hitung_metrik_harian(df_pegawai).sort_values("tanggal", ascending=False).head(14)
    headers = ["Tanggal", "SYS", "DIA", "Pulse", "MAP", "Kategori", "Catatan"]
    widths = [24, 16, 16, 18, 18, 44, 46]

    pdf.set_x(14)
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 7.8)
    for h, w in zip(headers, widths):
        pdf.cell(w, 6, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(30, 41, 59)
    for idx, row in enumerate(df_log.itertuples()):
        pdf.set_x(14)
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
        catatan = str(row.catatan) if pd.notna(row.catatan) and str(row.catatan).strip() != "" else "-"
        vals = [
            str(row.tanggal),
            f"{int(row.sys)}",
            f"{int(row.dia)}",
            f"{int(row.pulse)}",
            f"{row.MAP}",
            str(row.Kategori),
            catatan[:28],
        ]
        for v, w in zip(vals, widths):
            align = "L" if w >= 44 else "C"
            pdf.cell(w, 5.2, v, border=1, align=align, fill=fill)
        pdf.ln()

    pdf.output(pdf_path)

    # Bersihkan file chart sementara
    if os.path.exists(chart_path):
        os.remove(chart_path)

    return pdf_path
