# Raport Tracker

Aplikasi web manajemen, analisis, dan visualisasi nilai raport pribadi dari **Kelas 10 hingga Kelas 12** menggunakan Python, Streamlit, Pandas, Plotly, dan penyimpanan lokal JSON.

## Fitur Utama

- **Dashboard Akademik**: Ringkasan rata-rata keseluruhan, rata-rata semester terakhir, jumlah semester tercatat, total mata pelajaran unik, grafik perkembangan, sorotan akademik, dan tabel ringkasan semester.
- **Nilai Semester**: Tabel ringkasan seluruh semester (Kelas 10–12) dengan filter kelas/semester serta rincian mata pelajaran per semester.
- **Nilai Mata Pelajaran**: Perbandingan nilai mata pelajaran lintas semester secara otomatis (pencocokan nama persis, nilai kosong ditampilkan sebagai `—` dan tidak dihitung sebagai nol), pencarian, filter kategori, dan grafik performa.
- **Grafik Perkembangan**: Grafik tren keseluruhan, tren per mata pelajaran, serta perbandingan rata-rata antarsemester.
- **Kelola Nilai (CRUD)**: Tambah, edit, dan hapus nilai langsung dari antarmuka web dengan validasi input dan penyimpanan JSON atomik.
- **Backup & Data**: Unduh dan pulihkan backup JSON (dengan validasi & cadangan otomatis) serta ekspor tabel nilai ke CSV.
- **Pengaturan**: Konfigurasi nama aplikasi, ambang batas kategori (`Bagus`, `Sedang`, `Jelek`), preferensi tampilan, lokasi file data, dan reset data dengan konfirmasi.

## Struktur Proyek

```text
raport_tracker/
├── app.py
├── pages/
│   ├── dashboard.py
│   ├── semester_grades.py
│   ├── subject_grades.py
│   ├── progress.py
│   ├── grade_management.py
│   ├── backup.py
│   └── settings.py
├── data/
│   ├── nilai.json
│   └── settings.json
├── utils/
│   ├── data_manager.py
│   ├── calculations.py
│   ├── validators.py
│   └── visualization.py
├── assets/
│   ├── style.css
│   └── logo.png
├── requirements.txt
└── README.md
```

## Instalasi & Menjalankan di Windows 11

### 1. Prasyarat
- Python **3.11** atau lebih baru.

### 2. Buka Terminal (PowerShell) di Folder Proyek
```powershell
cd f:\Belajar_Fatih\nilai\raport_tracker
```

### 3. Buat Virtual Environment & Pasang Dependensi
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(Jika menggunakan `uv`)*:
```powershell
uv venv
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```

### 4. Jalankan Aplikasi
```powershell
streamlit run app.py
```

Aplikasi akan terbuka otomatis di browser pada `http://localhost:8501`.
