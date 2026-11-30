import io
import sqlite3
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from sample_data import (
    get_simulation_master,
    get_simulation_sales,
    get_simulation_on_order,
    get_six_test_scenarios,
)
from dss_engine import (
    validate_master_df,
    validate_sales_df,
    validate_on_order_df,
    run_dss_analysis,
)

# ---------------------------------------------------------
# KONFIGURASI HALAMAN & STYLE DASHBOARD MODERN (1 PORT)
# ---------------------------------------------------------
st.set_page_config(
    page_title="DelapanMart DSS | Smart Inventory & Purchasing",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Latar lembut seperti referensi card-based dashboard */
    .stApp {
        background-color: #F6F7FB;
        color: #1F2430;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #ECEEF5;
    }
    /* Top header banner */
    .topbar-card {
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 16px;
        padding: 16px 22px;
        margin-bottom: 18px;
        box-shadow: 0 2px 10px rgba(24, 32, 60, 0.03);
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .topbar-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: #1A1F36;
        margin: 0;
    }
    .topbar-sub {
        font-size: 0.86rem;
        color: #697386;
        margin: 2px 0 0 0;
    }
    /* Kartu KPI */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(24, 32, 60, 0.035);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #697386;
        margin-bottom: 8px;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 800;
        color: #1A1F36;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #7A869A;
        margin-top: 6px;
    }
    /* Panel Kartu Konten */
    .section-card {
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 16px;
        box-shadow: 0 4px 14px rgba(24, 32, 60, 0.03);
    }
    /* Badge Status */
    .badge-sim {
        background: #FFF4E5;
        color: #B95000;
        border: 1px solid #FFD8A8;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-actual {
        background: #E6FCF5;
        color: #087F5B;
        border: 1px solid #96F2D7;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-alert {
        background: #FFF0F3;
        color: #C92A2A;
        border: 1px solid #FFC9C9;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def format_rp(val: int | float) -> str:
    return f"Rp {int(round(val)):,}".replace(",", ".")


# ---------------------------------------------------------
# SQLITE UNTUK MENYIMPAN UMPAN BALIK PENGUJIAN
# ---------------------------------------------------------
DB_PATH = "delapanmart_feedback.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            tester_name TEXT,
            role TEXT,
            ease_score INTEGER,
            clarity_score INTEGER,
            usefulness_score INTEGER,
            notes TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_feedback(tester_name: str, role: str, ease: int, clarity: int, useful: int, notes: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO user_feedback (created_at, tester_name, role, ease_score, clarity_score, usefulness_score, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), tester_name, role, ease, clarity, useful, notes),
    )
    conn.commit()
    conn.close()


def load_feedback() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM user_feedback ORDER BY id DESC", conn)
    conn.close()
    return df


init_db()

# ---------------------------------------------------------
# INISIALISASI SESSION STATE
# ---------------------------------------------------------
if "dataset_label" not in st.session_state:
    st.session_state.dataset_label = "Dataset Simulasi DelapanMart (15 SKU)"
    st.session_state.is_simulation = True
    st.session_state.master_df = get_simulation_master()
    st.session_state.sales_df = get_simulation_sales()
    st.session_state.on_order_df = get_simulation_on_order()
    st.session_state.validation_warnings = []

if "safety_stock_days" not in st.session_state:
    st.session_state.safety_stock_days = 2
if "default_lead_time" not in st.session_state:
    st.session_state.default_lead_time = 2
if "overstock_coverage_days" not in st.session_state:
    st.session_state.overstock_coverage_days = 30
if "target_coverage_days" not in st.session_state:
    st.session_state.target_coverage_days = 7


def read_uploaded_table(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    raise ValueError("Format berkas harus CSV atau XLSX.")


# ---------------------------------------------------------
# SIDEBAR NAVIGASI
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛒 DelapanMart")
    st.caption("Smart Inventory & Purchasing DSS")
    st.markdown("---")

    page = st.radio(
        "MENU UTAMA",
        [
            "📊 Dashboard",
            "📥 Import Data",
            "📈 Analisis Persediaan",
            "🛍️ Rekomendasi Pembelian",
            "⚙️ Admin & Uji Skenario",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    if st.session_state.is_simulation:
        st.warning(
            "**Mode Dataset Simulasi**\n\n"
            "Data saat ini adalah simulasi prototype untuk pengujian alur & aturan, bukan data aktual DelapanMart."
        )
    else:
        st.success(f"**Dataset Aktif (Unggahan)**\n\n{st.session_state.dataset_label}")

{st.session_state.dataset_label}"
        )

    st.caption("DelapanMart DSS v2.4 • Satu Port Terpadu")


# ---------------------------------------------------------
# JALANKAN ANALISIS DSS PADA DATASET AKTIF
# ---------------------------------------------------------
res_df, summary = run_dss_analysis(
    st.session_state.master_df,
    st.session_state.sales_df,
    st.session_state.on_order_df,
    safety_stock_days=st.session_state.safety_stock_days,
    default_lead_time=st.session_state.default_lead_time,
    overstock_coverage_days=st.session_state.overstock_coverage_days,
    target_coverage_days=st.session_state.target_coverage_days,
)

# ---------------------------------------------------------
# TOP BAR GLOBAL
# ---------------------------------------------------------
col_search, col_badge = st.columns([3.2, 1.8])
with col_search:
    global_search = st.text_input(
        "Cari Produk",
        placeholder="🔍 Cari SKU, nama produk, atau kategori barang...",
        label_visibility="collapsed",
    )
with col_badge:
    mode_tag = (
        '<span class="badge-sim">Dataset Simulasi</span>'
        if st.session_state.is_simulation
        else '<span class="badge-actual">Data Unggahan CSV/XLSX</span>'
    )
    st.markdown(
        f'<div style="text-align:right; padding-top:4px;">'
        f'<span class="badge-alert">⚠️ {summary["reorder_count"]} Perlu Reorder</span> &nbsp; {mode_tag}'
        f'</div>',
        unsafe_allow_html=True,
    )

if global_search.strip():
    q = global_search.strip().lower()
    filtered_df = res_df[
        res_df["product_id"].str.lower().str.contains(q)
        | res_df["product_name"].str.lower().str.contains(q)
        | res_df["category"].str.lower().str.contains(q)
    ].copy()
else:
    filtered_df = res_df.copy()


def style_status_badge(val: str) -> str:
    if val == "REORDER":
        return "background-color: #FFF0F3; color: #C92A2A; font-weight: 700;"
    elif val == "MONITOR":
        return "background-color: #FFF9DB; color: #B95000; font-weight: 700;"
    return "background-color: #E6FCF5; color: #087F5B; font-weight: 700;"


# =========================================================
# HALAMAN 1: DASHBOARD UTAMA
# =========================================================
if page == "📊 Dashboard":
    st.markdown(
        f"""
        <div class="topbar-card">
            <div>
                <p class="topbar-title">Ringkasan Persediaan DelapanMart</p>
                <p class="topbar-sub">Prioritas pengadaan barang berbasis kondisi stok, laju penjualan, dan titik Reorder Point (ROP).</p>
            </div>
            <div style="text-align:right;">
                <span style="font-size:0.82rem; color:#697386;">Sumber: <b>{st.session_state.dataset_label}</b></span><br>
                <span style="font-size:0.8rem; color:#8892A4;">Periode Transaksi: {summary["period_days"]} Hari Kalender</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.validation_warnings:
        for w in st.session_state.validation_warnings:
            st.warning(w)

    # 4 Kartu KPI Utama
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">Total Produk</div>'
            f'<div class="kpi-value">{summary["total_sku"]} <span style="font-size:0.95rem;font-weight:600;color:#697386;">SKU</span></div>'
            f'<div class="kpi-sub">Nilai aset stok: {format_rp(summary["total_asset_value"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card" style="border-top: 4px solid #E03131;">'
            f'<div class="kpi-label" style="color:#C92A2A;">Perlu Reorder</div>'
            f'<div class="kpi-value" style="color:#C92A2A;">{summary["reorder_count"]} <span style="font-size:0.95rem;font-weight:600;color:#697386;">SKU</span></div>'
            f'<div class="kpi-sub">Segera dipesan ulang</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card" style="border-top: 4px solid #F08C00;">'
            f'<div class="kpi-label" style="color:#B95000;">Perlu Monitor</div>'
            f'<div class="kpi-value" style="color:#B95000;">{summary["monitor_count"]} <span style="font-size:0.95rem;font-weight:600;color:#697386;">SKU</span></div>'
            f'<div class="kpi-sub">Stok aman, pantau berkala</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card" style="border-top: 4px solid #0CA678;">'
            f'<div class="kpi-label" style="color:#087F5B;">Hold / Reduce</div>'
            f'<div class="kpi-value" style="color:#087F5B;">{summary["hold_count"]} <span style="font-size:0.95rem;font-weight:600;color:#697386;">SKU</span></div>'
            f'<div class="kpi-sub">Tunda / kurangi pembelian</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # Baris Visualisasi Grafik Tengah (Gaya Modern Card)
    c_chart1, c_chart2 = st.columns([1.35, 1])
    with c_chart1:
        st.markdown("#### Perbandingan Stok Efektif vs Batas ROP (Produk Prioritas)")
        chart_df = filtered_df.dropna(subset=["rop"]).head(10).copy()
        if not chart_df.empty:
            fig_bar = go.Figure()
            fig_bar.add_trace(
                go.Bar(
                    name="Stok Efektif (Fisik + On-Order)",
                    x=chart_df["product_name"],
                    y=chart_df["effective_stock"],
                    marker_color="#7950F2",
                )
            )
            fig_bar.add_trace(
                go.Scatter(
                    name="Batas ROP",
                    x=chart_df["product_name"],
                    y=chart_df["rop"],
                    mode="lines+markers",
                    line=dict(color="#FA5252", width=3),
                )
            )
            fig_bar.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="white",
                plot_bgcolor="white",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis_tickangle=-25,
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("Belum ada data ROP yang dapat divisualisasikan.")

    with c_chart2:
        st.markdown("#### Sebaran Kondisi Persediaan")
        dist_df = pd.DataFrame(
            {
                "Status": ["REORDER (Mendesak)", "MONITOR (Aman)", "HOLD / REDUCE (Berlebih)"],
                "Jumlah": [summary["reorder_count"], summary["monitor_count"], summary["hold_count"]],
            }
        )
        fig_donut = px.pie(
            dist_df,
            names="Status",
            values="Jumlah",
            hole=0.62,
            color="Status",
            color_discrete_map={
                "REORDER (Mendesak)": "#FA5252",
                "MONITOR (Aman)": "#FAB005",
                "HOLD / REDUCE (Berlebih)": "#12B886",
            },
        )
        fig_donut.update_layout(
            height=310,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="white",
            legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    # Tabel Produk yang Perlu Diperhatikan + Filter Pill
    st.markdown("#### Produk yang Perlu Diperhatikan")
    filter_choice = st.radio(
        "Filter Status:",
        ["Semua", "Perlu Perhatian (REORDER + MONITOR)", "REORDER", "MONITOR", "HOLD / REDUCE"],
        horizontal=True,
    )

    table_df = filtered_df.copy()
    if filter_choice == "Perlu Perhatian (REORDER + MONITOR)":
        table_df = table_df[table_df["status"].isin(["REORDER", "MONITOR"])]
    elif filter_choice in ["REORDER", "MONITOR", "HOLD / REDUCE"]:
        table_df = table_df[table_df["status"] == filter_choice]

    display_cols = table_df[
        ["product_id", "product_name", "category", "current_stock", "unit", "rop", "status", "action_text"]
    ].rename(
        columns={
            "product_id": "KODE",
            "product_name": "NAMA PRODUK",
            "category": "KATEGORI",
            "current_stock": "STOK FISIK",
            "unit": "SATUAN",
            "rop": "BATAS ROP",
            "status": "STATUS",
            "action_text": "TINDAKAN DISARANKAN",
        }
    )

    st.dataframe(
        display_cols.style.map(style_status_badge, subset=["STATUS"]),
        use_container_width=True,
        hide_index=True,
    )

    # Rincian Perhitungan Per Produk (Sesuai tombol Detail)
    with st.expander("🔍 Periksa Rincian & Dasar Perhitungan per Produk"):
        if not table_df.empty:
            selected_name = st.selectbox(
                "Pilih produk untuk melihat alasan keputusan & rumus perhitungan:",
                table_df["product_id"] + " - " + table_df["product_name"],
            )
            sel_id = selected_name.split(" - ")[0]
            item = table_df[table_df["product_id"] == sel_id].iloc[0]
            st.info(f"**Status: {item['status']}** — {item['reason']}")
            st.code(item["calc_breakdown"], language="text")

    # Ringkasan Anggaran Pengadaan & Auditabilitas
    b1, b2 = st.columns(2)
    with b1:
        st.markdown(
            f"""
            <div class="section-card">
                <div class="kpi-label">Ringkasan Anggaran Pengadaan</div>
                <div class="kpi-value">{format_rp(summary["total_budget"])}</div>
                <div class="kpi-sub">Diperhitungkan untuk <b>{summary["reorder_count"]} SKU</b> ({summary["total_reorder_units"]} unit fisik) berstatus REORDER.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with b2:
        valid_status = "100% Valid & Sinkron" if summary["has_sales_data"] else "Terbatas (Tanpa Riwayat Penjualan)"
        st.markdown(
            f"""
            <div class="section-card">
                <div class="kpi-label">Ringkasan Sumber Data & Auditabilitas</div>
                <p style="margin:6px 0 2px 0;"><b>Sumber Dataset:</b> {st.session_state.dataset_label}</p>
                <p style="margin:2px 0;"><b>Jumlah Dianalisis:</b> {summary["total_sku"]} SKU Terpetakan &nbsp;|&nbsp; <b>Status Validasi:</b> {valid_status}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


# =========================================================
# HALAMAN 2: IMPORT & VALIDASI DATA (CSV / XLSX)
# =========================================================
elif page == "📥 Import Data":
    st.markdown(
        """
        <div class="topbar-card">
            <div>
                <p class="topbar-title">Import & Validasi Data</p>
                <p class="topbar-sub">Unggah berkas CSV atau Excel (.xlsx) untuk Master Produk, Riwayat Penjualan, dan Pesanan On-Order.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Reset ke Dataset Simulasi
    col_sim1, col_sim2 = st.columns([3, 1.2])
    with col_sim1:
        st.markdown("**Dataset Simulasi DelapanMart**")
        st.caption("Muat ulang dataset simulasi prototype minimarket lokal (15 SKU produk harian) untuk pengujian.")
    with col_sim2:
        if st.button("🔄 Muat Ulang Dataset Simulasi", use_container_width=True):
            st.session_state.dataset_label = "Dataset Simulasi DelapanMart (15 SKU)"
            st.session_state.is_simulation = True
            st.session_state.master_df = get_simulation_master()
            st.session_state.sales_df = get_simulation_sales()
            st.session_state.on_order_df = get_simulation_on_order()
            st.session_state.validation_warnings = []
            st.success("Dataset simulasi berhasil dimuat ulang!")
            st.rerun()

    st.markdown("---")

    # Unduh Template CSV agar pengguna mudah menyiapkan berkas
    st.markdown("##### Unduh Template CSV Contoh")
    t1, t2, t3 = st.columns(3)
    with t1:
        st.download_button(
            "⬇️ Template 1_master_produk.csv",
            data=get_simulation_master().to_csv(index=False).encode("utf-8"),
            file_name="1_data_master_produk.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with t2:
        st.download_button(
            "⬇️ Template 2_transaksi_penjualan.csv",
            data=get_simulation_sales().to_csv(index=False).encode("utf-8"),
            file_name="2_data_transaksi_penjualan.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with t3:
        st.download_button(
            "⬇️ Template 3_pesanan_on_order.csv",
            data=get_simulation_on_order().to_csv(index=False).encode("utf-8"),
            file_name="3_data_pesanan_on_order.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.markdown("---")

    u1, u2, u3 = st.columns(3)
    with u1:
        st.markdown("**1. Master Produk (CSV/XLSX)**")
        st.caption("Wajib: `product_id`, `product_name`, `category`, `current_stock`, `unit`, `price`")
        file_master = st.file_uploader("Unggah Master Produk", type=["csv", "xlsx"], key="up_master")
    with u2:
        st.markdown("**2. Riwayat Penjualan (CSV/XLSX)**")
        st.caption("Wajib: `product_id`, `quantity`, `sale_date` (Opsional jika data transaksi terhapus)")
        file_sales = st.file_uploader("Unggah Riwayat Penjualan", type=["csv", "xlsx"], key="up_sales")
    with u3:
        st.markdown("**3. Pesanan On-Order (CSV/XLSX)**")
        st.caption("Opsional: `product_id`, `on_order_quantity`")
        file_oo = st.file_uploader("Unggah Pesanan On-Order", type=["csv", "xlsx"], key="up_oo")

    if st.button("✅ Validasi & Proses Data Unggahan", type="primary"):
        if file_master is None:
            st.error("Berkas **1. Master Produk** wajib diunggah terlebih dahulu.")
        else:
            try:
                raw_master = read_uploaded_table(file_master)
                raw_sales = read_uploaded_table(file_sales) if file_sales is not None else pd.DataFrame()
                raw_oo = read_uploaded_table(file_oo) if file_oo is not None else pd.DataFrame()

                ok_m, err_m, warn_m, clean_m = validate_master_df(raw_master)
                if not ok_m:
                    for e in err_m:
                        st.error(f"❌ {e}")
                else:
                    valid_ids = set(clean_m["product_id"].unique())
                    ok_s, err_s, warn_s, clean_s = validate_sales_df(raw_sales, valid_ids)
                    ok_o, err_o, warn_o, clean_o = validate_on_order_df(raw_oo, valid_ids)

                    all_errors = err_s + err_o
                    if all_errors:
                        for e in all_errors:
                            st.error(f"❌ {e}")
                    else:
                        all_warnings = warn_m + warn_s + warn_o
                        st.session_state.master_df = clean_m
                        st.session_state.sales_df = clean_s
                        st.session_state.on_order_df = clean_o
                        st.session_state.is_simulation = False
                        st.session_state.dataset_label = f"Unggahan: {file_master.name}"
                        st.session_state.validation_warnings = all_warnings

                        st.success(f"Data berhasil divalidasi! {len(clean_m)} SKU siap dianalisis.")
                        for w in all_warnings:
                            st.warning(f"⚠️ {w}")
                        st.rerun()
            except Exception as exc:
                st.error(f"Gagal membaca berkas: {exc}")

    st.markdown("#### Pratinjau Master Produk Aktif")
    st.dataframe(st.session_state.master_df, use_container_width=True, hide_index=True)


# =========================================================
# HALAMAN 3: ANALISIS PERSEDIAAN
# =========================================================
elif page == "📈 Analisis Persediaan":
    st.markdown(
        """
        <div class="topbar-card">
            <div>
                <p class="topbar-title">Analisis Posisi & Cakupan Persediaan</p>
                <p class="topbar-sub">Pemeriksaan laju penjualan harian, ketahanan stok (Coverage Days), dan titik ROP.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Nilai Aset Stok</div>'
            f'<div class="kpi-value">{format_rp(summary["total_asset_value"])}</div>'
            f'<div class="kpi-sub">Modal fisik di toko</div></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Rata-Rata Penjualan</div>'
            f'<div class="kpi-value">{summary["avg_daily_rate"]} <span style="font-size:0.95rem;">unit/hari</span></div>'
            f'<div class="kpi-sub">Laju pergerakan item</div></div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Stok Habis (0 Unit)</div>'
            f'<div class="kpi-value" style="color:#C92A2A;">{summary["out_of_stock_count"]} <span style="font-size:0.95rem;">SKU</span></div>'
            f'<div class="kpi-sub">Hilang potensi omzet</div></div>',
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Rata-Rata Ketahanan</div>'
            f'<div class="kpi-value">{summary["avg_coverage_days"]} <span style="font-size:0.95rem;">hari</span></div>'
            f'<div class="kpi-sub">Cakupan stok tersisa</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    analitik_cols = filtered_df[
        [
            "product_id",
            "product_name",
            "category",
            "current_stock",
            "on_order_quantity",
            "daily_rate",
            "lead_time_days",
            "rop",
            "target_stock",
            "coverage_days",
            "status",
        ]
    ].rename(
        columns={
            "product_id": "ID",
            "product_name": "NAMA PRODUK",
            "category": "KATEGORI",
            "current_stock": "STOK FISIK",
            "on_order_quantity": "ON-ORDER",
            "daily_rate": "LAJU/HARI",
            "lead_time_days": "LEAD TIME (HARI)",
            "rop": "ROP",
            "target_stock": "TARGET STOCK",
            "coverage_days": "COVERAGE (HARI)",
            "status": "STATUS",
        }
    )

    st.dataframe(
        analitik_cols.style.map(style_status_badge, subset=["STATUS"]),
        use_container_width=True,
        hide_index=True,
    )


# =========================================================
# HALAMAN 4: REKOMENDASI PEMBELIAN
# =========================================================
elif page == "🛍️ Rekomendasi Pembelian":
    st.markdown(
        """
        <div class="topbar-card">
            <div>
                <p class="topbar-title">Rekomendasi Pembelian Barang</p>
                <p class="topbar-sub">Panduan deterministik: REORDER (beli), MONITOR (pantau), dan HOLD / REDUCE (tunda).</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_filt, c_dl = st.columns([3, 1.3])
    with c_filt:
        rec_filter = st.selectbox(
            "Tampilkan Kategori Keputusan:",
            ["Semua Keputusan", "Hanya REORDER (Perlu Dipesan)", "MONITOR", "HOLD / REDUCE"],
        )
    rec_view = filtered_df.copy()
    if rec_filter == "Hanya REORDER (Perlu Dipesan)":
        rec_view = rec_view[rec_view["status"] == "REORDER"]
    elif rec_filter == "MONITOR":
        rec_view = rec_view[rec_view["status"] == "MONITOR"]
    elif rec_filter == "HOLD / REDUCE":
        rec_view = rec_view[rec_view["status"] == "HOLD / REDUCE"]

    export_df = rec_view[
        [
            "product_id",
            "product_name",
            "category",
            "current_stock",
            "unit",
            "rop",
            "status",
            "rec_qty",
            "rec_packs",
            "pack_size",
            "est_cost",
            "reason",
        ]
    ].copy()

    with c_dl:
        st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
        st.download_button(
            "⬇️ Unduh CSV Rekomendasi",
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name="rekomendasi_pembelian_delapanmart.csv",
            mime="text/csv",
            use_container_width=True,
        )

    display_rec = rec_view[
        [
            "product_id",
            "product_name",
            "category",
            "current_stock",
            "rop",
            "status",
            "action_text",
            "est_cost",
            "reason",
        ]
    ].copy()
    display_rec["est_cost"] = display_rec["est_cost"].apply(format_rp)
    display_rec = display_rec.rename(
        columns={
            "product_id": "ID",
            "product_name": "NAMA PRODUK",
            "category": "KATEGORI",
            "current_stock": "STOK FISIK",
            "rop": "BATAS ROP",
            "status": "STATUS",
            "action_text": "JUMLAH REKOMENDASI",
            "est_cost": "EST. BIAYA",
            "reason": "ALASAN KEPUTUSAN",
        }
    )

    st.dataframe(
        display_rec.style.map(style_status_badge, subset=["STATUS"]),
        use_container_width=True,
        hide_index=True,
    )


# =========================================================
# HALAMAN 5: ADMIN, 6 SKENARIO UJI & UMPAN BALIK PENGGUNA
# =========================================================
elif page == "⚙️ Admin & Uji Skenario":
    st.markdown(
        """
        <div class="topbar-card">
            <div>
                <p class="topbar-title">Pengaturan Parameter, 6 Skenario Uji & Umpan Balik</p>
                <p class="topbar-sub">Konfigurasi aturan DSS, muat 6 skenario uji Minggu 11, dan catat evaluasi pengelola/pekerja DelapanMart.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_param, col_scen = st.columns(2)

    with col_param:
        st.markdown("#### 1. Parameter Aturan Perhitungan")
        ss_days = st.number_input("Safety Stock (Hari)", min_value=0, max_value=14, value=st.session_state.safety_stock_days)
        lt_days = st.number_input("Default Lead Time Supplier (Hari)", min_value=1, max_value=14, value=st.session_state.default_lead_time)
        tc_days = st.number_input("Target Cakupan Stok Setelah Reorder (Hari)", min_value=3, max_value=30, value=st.session_state.target_coverage_days)
        ov_days = st.number_input("Ambang Batas Overstock / HOLD (Hari)", min_value=14, max_value=90, value=st.session_state.overstock_coverage_days)

        if st.button("💾 Simpan Parameter Perhitungan"):
            st.session_state.safety_stock_days = int(ss_days)
            st.session_state.default_lead_time = int(lt_days)
            st.session_state.target_coverage_days = int(tc_days)
            st.session_state.overstock_coverage_days = int(ov_days)
            st.success("Parameter berhasil diperbarui!")
            st.rerun()

    with col_scen:
        st.markdown("#### 2. Uji 6 Skenario Prototype (Minggu 11)")
        st.write(
            "Memuat 6 skenario uji terstruktur: **2 REORDER**, **2 MONITOR**, dan **2 HOLD / REDUCE** "
            "(termasuk simulasi data penjualan terhapus pada 1 produk)."
        )
        if st.button("🧪 Aktifkan 6 Skenario Uji", type="primary"):
            scen = get_six_test_scenarios()
            st.session_state.master_df = scen["master"]
            st.session_state.sales_df = scen["sales"]
            st.session_state.on_order_df = scen["on_order"]
            st.session_state.is_simulation = True
            st.session_state.dataset_label = "6 Skenario Uji Prototype (2 Reorder, 2 Monitor, 2 Hold)"
            st.session_state.validation_warnings = [
                "Catatan Pengujian: Produk UJI-H2 sengaja dibuat tanpa data penjualan untuk menguji penanganan data tidak lengkap."
            ]
            st.success("6 Skenario Uji aktif! Silakan buka menu Dashboard atau Rekomendasi Pembelian untuk memeriksa hasilnya.")
            st.rerun()

    st.markdown("---")
    st.markdown("#### 3. Form Umpan Balik Pengelola / Pekerja DelapanMart")
    with st.form("feedback_form"):
        f1, f2 = st.columns(2)
        with f1:
            tester_name = st.text_input("Nama Penguji / Pengelola", placeholder="Contoh: Budi (Pengelola DelapanMart)")
            ease_score = st.slider("Kemudahan Penggunaan Dashboard (1-5)", 1, 5, 5)
        with f2:
            role = st.selectbox("Peran", ["Pengelola Toko", "Pekerja / Kasir", "Tim Pengembang / Penguji"])
            clarity_score = st.slider("Kejelasan Alasan Rekomendasi (1-5)", 1, 5, 5)
        useful_score = st.slider("Manfaat untuk Keputusan Pembelian (1-5)", 1, 5, 5)
        notes = st.text_area("Masukan / Perbaikan yang Diperlukan", placeholder="Tuliskan bagian yang sudah membantu atau perlu diperbaiki...")
        submitted = st.form_submit_button("Kirim Umpan Balik")
        if submitted:
            if not tester_name.strip():
                st.error("Harap isi nama penguji terlebih dahulu.")
            else:
                save_feedback(tester_name.strip(), role, ease_score, clarity_score, useful_score, notes.strip())
                st.success("Terima kasih! Umpan balik berhasil disimpan.")

    fb_df = load_feedback()
    if not fb_df.empty:
        st.markdown("##### Riwayat Umpan Balik Tercatat")
        st.dataframe(fb_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Unduh Laporan Umpan Balik (CSV)",
            data=fb_df.to_csv(index=False).encode("utf-8"),
            file_name="umpan_balik_prototype_delapanmart.csv",
            mime="text/csv",
        )
