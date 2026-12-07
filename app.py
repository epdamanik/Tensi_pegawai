import os
from datetime import datetime, date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    klasifikasi_tensi,
    warna_kategori,
    hitung_metrik_harian,
    evaluasi_bulanan_pegawai,
)
from report_generator import generate_pdf_pegawai
from email_sender import kirim_email_laporan

# Konfigurasi Halaman
st.set_page_config(
    page_title="Sistem Pemantauan Tekanan Darah Pegawai",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Path Data
DATA_DIR = "data"
MASTER_PATH = os.path.join(DATA_DIR, "master_pegawai.csv")
LOG_PATH = os.path.join(DATA_DIR, "log_tensi.csv")
PDF_DIR = "output_pdf"

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(PDF_DIR, exist_ok=True)


def init_files():
    if not os.path.exists(MASTER_PATH):
        df_m = pd.DataFrame(columns=["nip", "nama", "unit", "email"])
        df_m.to_csv(MASTER_PATH, index=False)
    if not os.path.exists(LOG_PATH):
        df_l = pd.DataFrame(columns=["timestamp", "tanggal", "nip", "sys", "dia", "pulse", "catatan"])
        df_l.to_csv(LOG_PATH, index=False)


def load_data():
    init_files()
    df_master = pd.read_csv(MASTER_PATH, dtype={"nip": str})
    df_log = pd.read_csv(LOG_PATH, dtype={"nip": str})
    if not df_log.empty:
        df_log["sys"] = pd.to_numeric(df_log["sys"], errors="coerce")
        df_log["dia"] = pd.to_numeric(df_log["dia"], errors="coerce")
        df_log["pulse"] = pd.to_numeric(df_log["pulse"], errors="coerce")
        df_log = hitung_metrik_harian(df_log)
    return df_master, df_log


df_master, df_log = load_data()

# Sidebar Navigasi
with st.sidebar:
    st.title("🩺 Omron Health Monitor")
    st.caption("Dashboard Kesehatan Kerja & K3 Kantor")
    st.divider()
    menu = st.radio(
        "Navigasi Utama",
        [
            "📊 Dashboard & Analitik",
            "⌨️ Input Harian (Omron)",
            "📨 Laporan Bulanan (Tgl 1)",
            "👥 Master Data Pegawai",
        ],
    )
    st.divider()
    st.info(
        "**Alur Operasional:**\n"
        "1. Input hasil Omron setiap hari kerja.\n"
        "2. Pantau tren & peringatan dini.\n"
        "3. Tiap tanggal 1, cetak PDF & kirim otomatis ke email pegawai."
    )

# ==============================================================================
# MENU 1: DASHBOARD & ANALITIK
# ==============================================================================
if menu == "📊 Dashboard & Analitik":
    st.header("Dashboard Pemantauan Tekanan Darah Pegawai")

    if df_log.empty or df_master.empty:
        st.warning("Belum ada data pengukuran. Silakan tambahkan data pegawai dan mulai input harian.")
        st.stop()

    df_merged = df_log.merge(df_master, on="nip", how="left")
    df_merged["bulan"] = pd.to_datetime(df_merged["tanggal"]).dt.to_period("M").astype(str)
    daftar_bulan = sorted(df_merged["bulan"].unique(), reverse=True)

    col_f1, col_f2 = st.columns([1, 2])
    with col_f1:
        bulan_pilih = st.selectbox("Pilih Periode Bulan", daftar_bulan, index=0)
    with col_f2:
        mode_view = st.segmented_control(
            "Mode Tampilan",
            ["Ringkasan Kantor (HSE View)", "Detail Per Pegawai (Individual View)"],
            default="Ringkasan Kantor (HSE View)",
        )

    df_bulan = df_merged[df_merged["bulan"] == bulan_pilih].copy()

    if mode_view == "Ringkasan Kantor (HSE View)":
        # KPI Cards
        total_pegawai = len(df_master)
        pegawai_cek = df_bulan["nip"].nunique()
        avg_sys_kantor = df_bulan["sys"].mean()
        avg_dia_kantor = df_bulan["dia"].mean()
        kasus_tinggi = len(df_bulan[(df_bulan["sys"] >= 140) | (df_bulan["dia"] >= 90)])

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Partisipasi Pegawai", f"{pegawai_cek} / {total_pegawai}", f"{round(pegawai_cek/total_pegawai*100)}%")
        k2.metric("Rata-rata Tensi Kantor", f"{avg_sys_kantor:.1f} / {avg_dia_kantor:.1f}", "mmHg")
        k3.metric("Total Pengukuran", f"{len(df_bulan)} kali", f"Periode {bulan_pilih}")
        k4.metric("Temuan Tensi Tinggi (>=140/90)", f"{kasus_tinggi} kali", "Perlu Perhatian", delta_color="inverse")

        st.divider()

        c1, c2 = st.columns([1.4, 1])
        with c1:
            st.subheader("Tren Rata-rata Tensi Harian Kantor")
            df_harian_kantor = (
                df_bulan.groupby("tanggal", as_index=False)[["sys", "dia", "pulse"]]
                .mean()
                .sort_values("tanggal")
            )
            fig_kantor = go.Figure()
            fig_kantor.add_trace(go.Scatter(x=df_harian_kantor["tanggal"], y=df_harian_kantor["sys"], mode="lines+markers", name="Sistolik (SYS)", line=dict(color="#dc2626", width=2.5)))
            fig_kantor.add_trace(go.Scatter(x=df_harian_kantor["tanggal"], y=df_harian_kantor["dia"], mode="lines+markers", name="Diastolik (DIA)", line=dict(color="#2563eb", width=2.5)))
            fig_kantor.add_hline(y=120, line_dash="dash", line_color="#16a34a", annotation_text="Batas Optimal SYS (120)")
            fig_kantor.update_layout(height=340, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="mmHg")
            st.plotly_chart(fig_kantor, use_container_width=True)

        with c2:
            st.subheader("Distribusi Kategori Klinis")
            dist_kat = df_bulan["Kategori"].value_counts().reset_index()
            dist_kat.columns = ["Kategori", "Jumlah"]
            fig_pie = px.pie(
                dist_kat,
                names="Kategori",
                values="Jumlah",
                hole=0.45,
                color="Kategori",
                color_discrete_map={
                    "Normal": "#16a34a",
                    "Elevated (Pra-Hipertensi)": "#f59e0b",
                    "Hipertensi Derajat 1": "#ea580c",
                    "Hipertensi Derajat 2": "#dc2626",
                    "Krisis Hipertensi": "#7f1d1d",
                },
            )
            fig_pie.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=20))
            st.plotly_chart(fig_pie, use_container_width=True)

        st.subheader("Daftar Pantauan Khusus & Early Warning (Rata-rata >= 130/80 mmHg)")
        rekap_list = []
        for _, peg in df_master.iterrows():
            sub_df = df_bulan[df_bulan["nip"] == peg["nip"]]
            ev = evaluasi_bulanan_pegawai(sub_df)
            if ev:
                rekap_list.append({
                    "NIP": peg["nip"],
                    "Nama Pegawai": peg["nama"],
                    "Unit": peg["unit"],
                    "Jml Cek": ev["jumlah_ukur"],
                    "Rata-rata (SYS/DIA)": f"{ev['avg_sys']}/{ev['avg_dia']}",
                    "MAP": ev["avg_map"],
                    "Kategori": ev["kategori"],
                    "Status Tindak Lanjut": ev["status_tindak_lanjut"],
                })
        df_rekap = pd.DataFrame(rekap_list)
        st.dataframe(df_rekap, use_container_width=True, hide_index=True)

    else:
        # DETAIL PER PEGAWAI
        pilihan_pegawai = st.selectbox(
            "Pilih Pegawai",
            df_master["nip"] + " - " + df_master["nama"] + " (" + df_master["unit"] + ")",
        )
        nip_pilih = pilihan_pegawai.split(" - ")[0]
        info_peg = df_master[df_master["nip"] == nip_pilih].iloc[0]
        df_peg_bulan = df_bulan[df_bulan["nip"] == nip_pilih].sort_values("tanggal")

        if df_peg_bulan.empty:
            st.info("Tidak ada data pengukuran untuk pegawai ini pada bulan terpilih.")
        else:
            ev = evaluasi_bulanan_pegawai(df_peg_bulan)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Rata-rata Tensi", f"{ev['avg_sys']}/{ev['avg_dia']} mmHg", ev["kategori"])
            m2.metric("Rata-rata Nadi & RPP", f"{ev['avg_pulse']} bpm", f"RPP: {int(ev['avg_rpp']):,}")
            m3.metric("Tertinggi / Terendah", ev["max_tensi"], f"Min: {ev['min_tensi']}")
            m4.metric("MAP & SD Sistolik", f"{ev['avg_map']} mmHg", f"SD: {ev['sd_sys']} mmHg")

            if ev["status_tindak_lanjut"] in ["Konsultasi Medis", "Pantau Ketat"]:
                st.error(f"**Rekomendasi Otomatis ({ev['status_tindak_lanjut']}):** {ev['rekomendasi']}")
            else:
                st.success(f"**Rekomendasi Otomatis ({ev['status_tindak_lanjut']}):** {ev['rekomendasi']}")

            fig_ind = go.Figure()
            fig_ind.add_hrect(y0=90, y1=120, fillcolor="#dcfce7", opacity=0.4, line_width=0, annotation_text="Zona Optimal")
            fig_ind.add_trace(go.Scatter(x=df_peg_bulan["tanggal"], y=df_peg_bulan["sys"], mode="lines+markers", name="Sistolik (SYS)", line=dict(color="#dc2626", width=2.5)))
            fig_ind.add_trace(go.Scatter(x=df_peg_bulan["tanggal"], y=df_peg_bulan["dia"], mode="lines+markers", name="Diastolik (DIA)", line=dict(color="#2563eb", width=2.5)))
            fig_ind.add_trace(go.Scatter(x=df_peg_bulan["tanggal"], y=df_peg_bulan["pulse"], mode="lines+markers", name="Nadi (Pulse)", line=dict(color="#0d9488", width=1.8, dash="dot")))
            fig_ind.update_layout(
                title=f"Grafik Tren Harian - {info_peg['nama']} ({bulan_pilih})",
                height=360,
                yaxis_title="mmHg / bpm",
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig_ind, use_container_width=True)

            st.subheader("Riwayat Pengukuran Bulan Ini")
            st.dataframe(
                df_peg_bulan[["tanggal", "sys", "dia", "pulse", "MAP", "PP", "RPP", "Kategori", "catatan"]],
                use_container_width=True,
                hide_index=True,
            )

# ==============================================================================
# MENU 2: INPUT HARIAN (OMRON)
# ==============================================================================
elif menu == "⌨️ Input Harian (Omron)":
    st.header("Input Pemeriksaan Harian (Omron Digital)")
    st.write("Masukkan angka yang tampil pada layar alat tensi Omron setelah pegawai duduk tenang minimal 5 menit.")

    if df_master.empty:
        st.warning("Master data pegawai masih kosong. Tambahkan pegawai terlebih dahulu di menu Master Data Pegawai.")
        st.stop()

    col_form, col_today = st.columns([1.1, 1])

    with col_form:
        with st.form("form_input_omron", clear_on_submit=True):
            tgl_ukur = st.date_input("Tanggal Pemeriksaan", value=date.today())
            pilihan_peg = st.selectbox(
                "Nama / NIP Pegawai",
                df_master["nip"] + " - " + df_master["nama"] + " (" + df_master["unit"] + ")",
            )
            c_sys, c_dia, c_pulse = st.columns(3)
            with c_sys:
                val_sys = st.number_input("Sistolik (SYS)", min_value=60, max_value=260, value=118, step=1)
            with c_dia:
                val_dia = st.number_input("Diastolik (DIA)", min_value=40, max_value=160, value=76, step=1)
            with c_pulse:
                val_pulse = st.number_input("Denyut Nadi (Pulse)", min_value=35, max_value=200, value=74, step=1)

            catatan = st.text_input("Catatan Kondisi (Opsional)", placeholder="Contoh: Habis jalan cepat, kurang tidur, dll.")
            submitted = st.form_submit_button("💾 Simpan Hasil Pengukuran", type="primary", use_container_width=True)

            if submitted:
                nip_input = pilihan_peg.split(" - ")[0]
                nama_input = pilihan_peg.split(" - ")[1].split(" (")[0]
                kat_hasil = klasifikasi_tensi(val_sys, val_dia)

                new_row = pd.DataFrame([{
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "tanggal": tgl_ukur.strftime("%Y-%m-%d"),
                    "nip": nip_input,
                    "sys": int(val_sys),
                    "dia": int(val_dia),
                    "pulse": int(val_pulse),
                    "catatan": catatan.strip(),
                }])
                new_row.to_csv(LOG_PATH, mode="a", header=False, index=False)

                if val_sys >= 160 or val_dia >= 100:
                    st.error(
                        f"⚠️ **SAFETY GUARD ALERT ({nama_input} - {val_sys}/{val_dia} mmHg):** "
                        "Tekanan darah terdeteksi sangat tinggi! Minta pegawai beristirahat tenang 10-15 menit lalu lakukan pengukuran ulang sebelum kembali beraktivitas."
                    )
                elif kat_hasil == "Normal":
                    st.success(f"✅ Data **{nama_input}** ({val_sys}/{val_dia} mmHg, Nadi {val_pulse}) tersimpan. Status: **{kat_hasil}**.")
                else:
                    st.warning(f"ℹ️ Data **{nama_input}** ({val_sys}/{val_dia} mmHg, Nadi {val_pulse}) tersimpan. Status: **{kat_hasil}**.")

    with col_today:
        st.subheader(f"Log Input Tanggal {date.today().strftime('%Y-%m-%d')}")
        _, df_log_fresh = load_data()
        df_hari_ini = df_log_fresh[df_log_fresh["tanggal"] == date.today().strftime("%Y-%m-%d")].merge(
            df_master, on="nip", how="left"
        )
        if df_hari_ini.empty:
            st.info("Belum ada data masuk untuk hari ini.")
        else:
            st.metric("Sudah Cek Hari Ini", f"{df_hari_ini['nip'].nunique()} / {len(df_master)} Pegawai")
            st.dataframe(
                df_hari_ini[["nama", "sys", "dia", "pulse", "Kategori"]].sort_index(ascending=False),
                use_container_width=True,
                hide_index=True,
            )

# ==============================================================================
# MENU 3: LAPORAN BULANAN & KIRIM EMAIL (TANGGAL 1)
# ==============================================================================
elif menu == "📨 Laporan Bulanan (Tgl 1)":
    st.header("Generator Laporan Bulanan & Pengiriman Email")
    st.write("Halaman ini digunakan setiap tanggal 1 untuk mengolah rekap bulan sebelumnya, mencetak PDF per pegawai, dan mengirimkannya ke email masing-masing.")

    if df_log.empty:
        st.warning("Belum ada data pengukuran yang dapat diolah.")
        st.stop()

    df_merged = df_log.merge(df_master, on="nip", how="left")
    df_merged["bulan"] = pd.to_datetime(df_merged["tanggal"]).dt.to_period("M").astype(str)
    daftar_bulan = sorted(df_merged["bulan"].unique(), reverse=True)

    col_p1, col_p2 = st.columns([1, 2])
    with col_p1:
        periode_pilih = st.selectbox("Pilih Periode Laporan (YYYY-MM)", daftar_bulan)
    with col_p2:
        nama_periode_cetak = st.text_input(
            "Label Periode di Kop Surat PDF",
            value=pd.Period(periode_pilih).strftime("%B %Y"),
        )

    df_target = df_merged[df_merged["bulan"] == periode_pilih].copy()

    # Susun tabel pratinjau evaluasi seluruh pegawai
    rows_preview = []
    paket_laporan = []
    for _, peg in df_master.iterrows():
        sub_df = df_target[df_target["nip"] == peg["nip"]]
        ev = evaluasi_bulanan_pegawai(sub_df)
        if ev:
            rows_preview.append({
                "NIP": peg["nip"],
                "Nama": peg["nama"],
                "Email": peg["email"],
                "Jml Cek": ev["jumlah_ukur"],
                "Rata-rata": f"{ev['avg_sys']}/{ev['avg_dia']}",
                "Kategori": ev["kategori"],
                "Tindak Lanjut": ev["status_tindak_lanjut"],
            })
            paket_laporan.append((peg.to_dict(), sub_df, ev))

    if not rows_preview:
        st.info("Tidak ada pegawai dengan data pengukuran pada periode ini.")
        st.stop()

    st.subheader(f"Pratinjau Evaluasi Bulanan ({len(rows_preview)} Pegawai)")
    st.dataframe(pd.DataFrame(rows_preview), use_container_width=True, hide_index=True)

    st.divider()
    col_btn1, col_btn2 = st.columns(2)

    with col_btn1:
        if st.button("📄 Generate Semua PDF Saja (Simpan Lokal)", use_container_width=True):
            progress = st.progress(0)
            generated_files = []
            for idx, (peg_info, sub_df, ev) in enumerate(paket_laporan):
                pdf_file = generate_pdf_pegawai(peg_info, sub_df, ev, nama_periode_cetak, PDF_DIR)
                generated_files.append(pdf_file)
                progress.progress((idx + 1) / len(paket_laporan))
            st.success(f"Berhasil membuat {len(generated_files)} file PDF di folder `{PDF_DIR}/`.")

    with col_btn2:
        if st.button("🚀 Generate PDF & Kirim ke Email Masing-Masing", type="primary", use_container_width=True):
            progress = st.progress(0)
            status_log = []
            for idx, (peg_info, sub_df, ev) in enumerate(paket_laporan):
                pdf_file = generate_pdf_pegawai(peg_info, sub_df, ev, nama_periode_cetak, PDF_DIR)
                ok, msg = kirim_email_laporan(
                    email_tujuan=peg_info["email"],
                    nama_pegawai=peg_info["nama"],
                    periode_label=nama_periode_cetak,
                    evaluasi=ev,
                    pdf_path=pdf_file,
                )
                status_log.append({
                    "Nama": peg_info["nama"],
                    "Email": peg_info["email"],
                    "Status Pengiriman": "✅ Terkirim" if ok else f"❌ Gagal: {msg}",
                })
                progress.progress((idx + 1) / len(paket_laporan))

            st.subheader("Log Hasil Pengiriman Email")
            st.dataframe(pd.DataFrame(status_log), use_container_width=True, hide_index=True)

# ==============================================================================
# MENU 4: MASTER DATA PEGAWAI
# ==============================================================================
elif menu == "👥 Master Data Pegawai":
    st.header("Manajemen Master Data Pegawai")
    st.write("Kelola daftar pegawai beserta alamat email tujuan pengiriman laporan bulanan.")

    with st.expander("➕ Tambah Pegawai Baru", expanded=False):
        with st.form("form_tambah_pegawai", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                nip_baru = st.text_input("NIP / ID Pegawai")
                nama_baru = st.text_input("Nama Lengkap & Gelar")
            with c2:
                unit_baru = st.text_input("Unit Kerja / Bagian")
                email_baru = st.text_input("Email Pegawai")

            if st.form_submit_button("Simpan Pegawai", type="primary"):
                if not nip_baru or not nama_baru or not email_baru:
                    st.error("NIP, Nama, dan Email wajib diisi.")
                elif nip_baru in df_master["nip"].values:
                    st.error("NIP tersebut sudah terdaftar.")
                else:
                    df_new = pd.DataFrame([{
                        "nip": nip_baru.strip(),
                        "nama": nama_baru.strip(),
                        "unit": unit_baru.strip(),
                        "email": email_baru.strip(),
                    }])
                    df_new.to_csv(MASTER_PATH, mode="a", header=False, index=False)
                    st.success(f"Pegawai **{nama_baru}** berhasil ditambahkan.")
                    st.rerun()

    st.subheader(f"Daftar Pegawai Terdaftar ({len(df_master)} Orang)")
    st.dataframe(df_master, use_container_width=True, hide_index=True)
