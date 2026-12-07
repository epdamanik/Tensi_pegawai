# 🩺 Dashboard Pemantauan Tekanan Darah Pegawai (Omron + Streamlit)

Aplikasi web berbasis **Streamlit** untuk pencatatan harian tekanan darah pegawai menggunakan alat tensi digital **Omron**, analitik kesehatan kerja (*occupational health*), serta generator otomatis **Laporan Bulanan (PDF)** yang dikirim langsung ke email masing-masing pegawai setiap tanggal 1.

## ✨ Fitur Utama
1. **Input Harian Cepat & Safety Guard**:
   - Input ringkas: **Sistolik (SYS)**, **Diastolik (DIA)**, dan **Denyut Nadi (Pulse)**.
   - Peringatan otomatis (*Safety Guard*) jika tekanan darah melewati ambang batas kritis (`>= 160/100 mmHg`).
2. **Analitik Kardiovaskular Otomatis (`analytics.py`)**:
   - Klasifikasi klinis berdasarkan pedoman **AHA/ACC** (*Normal*, *Elevated*, *Hipertensi Derajat 1*, *Hipertensi Derajat 2*, *Krisis Hipertensi*).
   - Perhitungan **MAP** (*Mean Arterial Pressure*), **PP** (*Pulse Pressure*), **RPP** (*Rate Pressure Product* / beban kerja jantung), dan **BPV** (*Blood Pressure Variability* / Standar Deviasi).
   - Mesin rekomendasi otomatis (*rule-based*) berdasarkan tren, variabilitas, dan frekuensi lonjakan bulanan.
3. **Dashboard Interaktif Dua Perspektif**:
   - **Ringkasan Kantor (HSE View)**: Tingkat partisipasi harian, rata-rata tensi kantor, distribusi kategori klinis, dan daftar *early warning*.
   - **Detail Per Pegawai (Individual View)**: Grafik tren harian dengan pita zona optimal serta evaluasi rekomendasi bulanan.
4. **Laporan Bulanan PDF & Batch Email (`report_generator.py` & `email_sender.py`)**:
   - Setiap tanggal 1, sistem mencetak laporan PDF 1 halaman A4 lengkap dengan grafik tren harian dan kotak rekomendasi, lalu mengirimkannya ke email masing-masing pegawai via SMTP.

## 📂 Struktur Direktori
```text
dashboard_tensi_kantor/
├── app.py                  # Aplikasi utama Streamlit
├── analytics.py            # Perhitungan metrik klinis & mesin rekomendasi otomatis
├── report_generator.py     # Pembuat grafik matplotlib & cetak PDF A4 (FPDF2)
├── email_sender.py         # Pengirim email massal dengan lampiran PDF (SMTP)
├── requirements.txt        # Daftar library Python
├── .env.example            # Template konfigurasi email SMTP
├── .gitignore              # Aturan pengecualian file sensitif untuk Git
├── data/
│   ├── master_pegawai.csv  # Data induk pegawai (NIP, Nama, Unit, Email)
│   └── log_tensi.csv       # Log pengukuran harian Omron
└── output_pdf/             # Direktori hasil generate PDF bulanan
```

## 🚀 Cara Instalasi & Menjalankan Lokal
1. **Clone repository ini:**
   ```bash
   git clone https://github.com/username-anda/dashboard-tensi-kantor.git
   cd dashboard-tensi-kantor
   ```
2. **Install dependensi:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Konfigurasi Email SMTP (Opsional untuk fitur kirim email):**
   Salin `.env.example` menjadi `.env`, lalu isi kredensial email pengirim (jika menggunakan Gmail, gunakan **App Password**):
   ```bash
   cp .env.example .env
   ```
4. **Jalankan aplikasi Streamlit:**
   ```bash
   streamlit run app.py
   ```
