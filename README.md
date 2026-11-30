# DelapanMart DSS — Smart Inventory & Purchasing Decision Support System

Prototype dashboard interaktif berbasis web (satu port terpadu menggunakan **Python, Pandas, Streamlit, Plotly, dan SQLite**) untuk membantu pengelola dan pekerja DelapanMart mengambil keputusan pengadaan barang (`REORDER`, `MONITOR`, dan `HOLD / REDUCE`).

## Fitur Utama
1. **Impor & Validasi Data (CSV/XLSX)**: mendukung unggah Master Produk, Riwayat Penjualan, dan Pesanan On-Order serta dataset simulasi bawaan 15 SKU.
2. **Klasifikasi Keputusan Persediaan**: mengelompokkan item secara deterministik ke dalam `REORDER`, `MONITOR`, dan `HOLD / REDUCE` beserta alasan keputusan.
3. **Rekomendasi Pembelian & Transparansi Hitungan**: menghitung kuantitas saran pembelian, pembulatan kemasan/pack, estimasi biaya, serta langkah perhitungan manual (tidak memaksakan angka jika data pendukung kurang).
4. **6 Skenario Uji & Form Umpan Balik**: tersedia di menu *Admin & Uji Skenario*.

## Cara Hosting Gratis Tanpa CMD (Lewat Browser)
1. Buat repositori baru di **GitHub** (pilih *Public*).
2. Klik **Add file -> Upload files**, lalu seret seluruh file (`streamlit_app.py`, `dss_engine.py`, `sample_data.py`, `requirements.txt`, `README.md`) dan klik **Commit changes**.
3. Buka **https://share.streamlit.io**, login dengan GitHub, klik **New app**, pilih repositori kamu, isi Main file path dengan `streamlit_app.py`, lalu klik **Deploy**.
