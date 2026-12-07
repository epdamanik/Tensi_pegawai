import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def kirim_email_laporan(
    email_tujuan: str,
    nama_pegawai: str,
    periode_label: str,
    evaluasi: dict,
    pdf_path: str,
) -> tuple[bool, str]:
    """Mengirimkan email laporan tekanan darah bulanan beserta lampiran PDF ke masing-masing pegawai."""
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_email = os.getenv("SMTP_EMAIL", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    sender_name = os.getenv("SENDER_NAME", "Tim Kesehatan Kerja Kantor")

    if not smtp_email or not smtp_password:
        return False, "Konfigurasi SMTP_EMAIL / SMTP_PASSWORD di file .env belum diisi."

    if not os.path.exists(pdf_path):
        return False, f"File PDF tidak ditemukan: {pdf_path}"

    msg = EmailMessage()
    msg["Subject"] = f"[Laporan Kesehatan Kerja] Ringkasan Tekanan Darah Bulan {periode_label} - {nama_pegawai}"
    msg["From"] = f"{sender_name} <{smtp_email}>"
    msg["To"] = email_tujuan

    body_text = f"""Yth. Bapak/Ibu {nama_pegawai},

Berikut kami sampaikan ringkasan hasil pemantauan tekanan darah harian Anda selama periode {periode_label} menggunakan alat tensi digital Omron kantor:

- Jumlah Pemeriksaan : {evaluasi['jumlah_ukur']} hari kerja
- Rata-rata Tensi    : {evaluasi['avg_sys']}/{evaluasi['avg_dia']} mmHg
- Rata-rata Nadi     : {evaluasi['avg_pulse']} bpm
- Kategori Dominan   : {evaluasi['kategori']}

Catatan & Rekomendasi:
{evaluasi['rekomendasi']}

Detail grafik tren harian dan rincian pengukuran lengkap dapat Anda lihat pada dokumen PDF terlampir.
Jaga selalu kesehatan Anda.

Salam sehat,
{sender_name}
"""
    msg.set_content(body_text)

    with open(pdf_path, "rb") as f:
        pdf_data = f.read()
        msg.add_attachment(
            pdf_data,
            maintype="application",
            subtype="pdf",
            filename=os.path.basename(pdf_path),
        )

    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.send_message(msg)
        return True, "Terkirim"
    except Exception as e:
        return False, str(e)
