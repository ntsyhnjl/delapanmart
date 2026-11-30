import math
import pandas as pd
import numpy as np


REQUIRED_MASTER_COLS = ["product_id", "product_name", "category", "current_stock", "unit", "price"]
REQUIRED_SALES_COLS = ["product_id", "quantity", "sale_date"]
REQUIRED_ON_ORDER_COLS = ["product_id", "on_order_quantity"]


def validate_master_df(df: pd.DataFrame) -> tuple[bool, list[str], list[str], pd.DataFrame]:
    """Validasi file Master Produk (CSV/XLSX)."""
    errors = []
    warnings = []
    if df is None or df.empty:
        return False, ["File Master Produk kosong atau tidak terbaca."], warnings, pd.DataFrame()

    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_cols = [c for c in REQUIRED_MASTER_COLS if c not in df.columns]
    if missing_cols:
        errors.append(f"Kolom wajib Master Produk tidak ditemukan: {', '.join(missing_cols)}")
        return False, errors, warnings, df

    # Cek nilai kosong pada kolom wajib
    for col in REQUIRED_MASTER_COLS:
        null_rows = df[df[col].isna() | (df[col].astype(str).str.strip() == "")]
        if not null_rows.empty:
            errors.append(f"Kolom '{col}' memiliki {len(null_rows)} baris kosong.")

    # Cek duplikasi product_id
    df["product_id"] = df["product_id"].astype(str).str.strip()
    dup_ids = df[df["product_id"].duplicated()]["product_id"].unique().tolist()
    if dup_ids:
        errors.append(f"Ditemukan duplikasi product_id: {', '.join(dup_ids)}")

    # Validasi numerik wajib
    for num_col in ["current_stock", "price"]:
        converted = pd.to_numeric(df[num_col], errors="coerce")
        if converted.isna().any():
            errors.append(f"Kolom '{num_col}' mengandung format bukan angka.")
        elif (converted < 0).any():
            errors.append(f"Kolom '{num_col}' mengandung nilai negatif.")
        else:
            df[num_col] = converted

    # Kolom opsional / parameter pendukung
    optional_defaults = {
        "min_stock": np.nan,
        "lead_time_days": np.nan,
        "target_stock": np.nan,
        "pack_size": 1,
        "moq": 1,
    }
    for opt_col, default_val in optional_defaults.items():
        if opt_col not in df.columns:
            df[opt_col] = default_val
            warnings.append(f"Kolom opsional '{opt_col}' tidak tersedia; sistem menggunakan parameter default.")
        else:
            df[opt_col] = pd.to_numeric(df[opt_col], errors="coerce")
            if opt_col in ["pack_size", "moq"]:
                df[opt_col] = df[opt_col].fillna(1).clip(lower=1)

    return len(errors) == 0, errors, warnings, df


def validate_sales_df(df: pd.DataFrame, valid_product_ids: set[str]) -> tuple[bool, list[str], list[str], pd.DataFrame]:
    """Validasi file Riwayat Penjualan (CSV/XLSX)."""
    errors = []
    warnings = []
    if df is None or df.empty:
        warnings.append("Riwayat penjualan tidak diunggah/kosong. Sistem tidak akan memaksakan perhitungan kuantitas berbasis penjualan.")
        return True, errors, warnings, pd.DataFrame(columns=REQUIRED_SALES_COLS)

    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_cols = [c for c in REQUIRED_SALES_COLS if c not in df.columns]
    if missing_cols:
        errors.append(f"Kolom wajib Riwayat Penjualan tidak ditemukan: {', '.join(missing_cols)}")
        return False, errors, warnings, df

    df["product_id"] = df["product_id"].astype(str).str.strip()
    qty_num = pd.to_numeric(df["quantity"], errors="coerce")
    if qty_num.isna().any():
        errors.append("Kolom 'quantity' pada Riwayat Penjualan mengandung format bukan angka.")
    elif (qty_num < 0).any():
        errors.append("Kolom 'quantity' pada Riwayat Penjualan mengandung angka negatif.")
    else:
        df["quantity"] = qty_num

    parsed_dates = pd.to_datetime(df["sale_date"], errors="coerce")
    if parsed_dates.isna().any():
        errors.append("Kolom 'sale_date' mengandung format tanggal yang tidak valid (gunakan YYYY-MM-DD).")
    else:
        df["sale_date"] = parsed_dates

    unknown_ids = set(df["product_id"].unique()) - valid_product_ids
    if unknown_ids:
        warnings.append(f"Terdapat {len(unknown_ids)} product_id pada transaksi yang tidak ada di Master Produk (diabaikan).")
        df = df[df["product_id"].isin(valid_product_ids)]

    return len(errors) == 0, errors, warnings, df


def validate_on_order_df(df: pd.DataFrame, valid_product_ids: set[str]) -> tuple[bool, list[str], list[str], pd.DataFrame]:
    """Validasi file Pesanan On-Order (opsional)."""
    errors = []
    warnings = []
    if df is None or df.empty:
        return True, errors, warnings, pd.DataFrame(columns=REQUIRED_ON_ORDER_COLS)

    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_cols = [c for c in REQUIRED_ON_ORDER_COLS if c not in df.columns]
    if missing_cols:
        errors.append(f"Kolom wajib On-Order tidak ditemukan: {', '.join(missing_cols)}")
        return False, errors, warnings, df

    df["product_id"] = df["product_id"].astype(str).str.strip()
    qty_num = pd.to_numeric(df["on_order_quantity"], errors="coerce")
    if qty_num.isna().any() or (qty_num < 0).any():
        errors.append("Kolom 'on_order_quantity' harus berupa angka >= 0.")
    else:
        df["on_order_quantity"] = qty_num

    df = df[df["product_id"].isin(valid_product_ids)]
    return len(errors) == 0, errors, warnings, df


def run_dss_analysis(
    master_df: pd.DataFrame,
    sales_df: pd.DataFrame,
    on_order_df: pd.DataFrame,
    safety_stock_days: int = 2,
    default_lead_time: int = 2,
    overstock_coverage_days: int = 30,
    target_coverage_days: int = 7,
) -> tuple[pd.DataFrame, dict]:
    """
    Menjalankan logika klasifikasi REORDER, MONITOR, dan HOLD / REDUCE
    serta menghitung rekomendasi pembelian bila data mencukupi.
    """
    df = master_df.copy()

    # Agregasi On-Order
    if on_order_df is not None and not on_order_df.empty:
        oo_agg = on_order_df.groupby("product_id", as_index=False)["on_order_quantity"].sum()
        df = df.merge(oo_agg, on="product_id", how="left")
    else:
        df["on_order_quantity"] = 0.0
    df["on_order_quantity"] = df["on_order_quantity"].fillna(0.0)

    # Agregasi Penjualan
    has_sales_data = sales_df is not None and not sales_df.empty
    if has_sales_data:
        min_dt = sales_df["sale_date"].min()
        max_dt = sales_df["sale_date"].max()
        period_days = max(int((max_dt - min_dt).days) + 1, 1)
        sales_agg = (
            sales_df.groupby("product_id", as_index=False)
            .agg(total_sold=("quantity", "sum"), tx_days=("sale_date", "nunique"))
        )
        df = df.merge(sales_agg, on="product_id", how="left")
        df["total_sold"] = df["total_sold"].fillna(0.0)
        df["tx_days"] = df["tx_days"].fillna(0).astype(int)
    else:
        period_days = 0
        df["total_sold"] = 0.0
        df["tx_days"] = 0

    results = []
    for _, row in df.iterrows():
        stock = float(row["current_stock"])
        on_order = float(row["on_order_quantity"])
        effective_stock = stock + on_order
        price = float(row["price"])
        unit = str(row["unit"])
        pack_size = int(max(1, row["pack_size"])) if pd.notna(row["pack_size"]) else 1
        moq = int(max(1, row["moq"])) if pd.notna(row["moq"]) else 1
        lead_time = int(row["lead_time_days"]) if pd.notna(row["lead_time_days"]) else int(default_lead_time)
        min_stock = float(row["min_stock"]) if pd.notna(row["min_stock"]) else np.nan
        target_stock_file = float(row["target_stock"]) if pd.notna(row["target_stock"]) else np.nan

        daily_rate = round(row["total_sold"] / period_days, 2) if (has_sales_data and period_days > 0 and row["total_sold"] > 0) else 0.0

        # Tentukan ROP & Target Stock
        if daily_rate > 0:
            rop = round(daily_rate * (lead_time + safety_stock_days), 1)
            target_stock = (
                int(round(target_stock_file))
                if pd.notna(target_stock_file) and target_stock_file > 0
                else int(math.ceil(daily_rate * (lead_time + safety_stock_days + target_coverage_days)))
            )
            coverage_days = round(stock / daily_rate, 1)
            can_calculate_qty = True
        elif pd.notna(min_stock) and min_stock > 0:
            # Fallback bila riwayat transaksi terhapus/tidak ada, tapi stok minimum tersedia di kasir
            rop = round(min_stock, 1)
            target_stock = int(round(target_stock_file)) if pd.notna(target_stock_file) and target_stock_file > 0 else np.nan
            coverage_days = np.nan
            can_calculate_qty = pd.notna(target_stock)
        else:
            rop = np.nan
            target_stock = np.nan
            coverage_days = np.nan
            can_calculate_qty = False

        # Klasifikasi Deterministik
        if pd.isna(rop):
            status = "HOLD / REDUCE"
            reason = (
                "Data penjualan dan stok minimum tidak tersedia/tidak mencukupi. "
                "Sistem menahan rekomendasi pembelian agar tidak terjadi keputusan tanpa dasar data."
            )
            rec_qty = 0
            rec_packs = 0
            est_cost = 0
            action_text = "Data kurang (Tahan pembelian)"
            calc_breakdown = "Tidak ada data penjualan & min_stock -> kuantitas pembelian tidak dipaksakan."
        elif effective_stock <= rop:
            status = "REORDER"
            if stock == 0:
                urgency = f"Stok fisik habis (0 {unit}). "
            else:
                urgency = f"Posisi stok efektif ({effective_stock:g} {unit}) berada di bawah/sama dengan batas ROP ({rop:g} {unit}). "

            if can_calculate_qty and pd.notna(target_stock):
                raw_need = max(0.0, float(target_stock) - effective_stock)
                needed_with_moq = max(raw_need, float(moq)) if raw_need > 0 else 0.0
                rec_packs = int(math.ceil(needed_with_moq / pack_size)) if needed_with_moq > 0 else 0
                rec_qty = rec_packs * pack_size
                est_cost = int(round(rec_qty * price))
                action_text = f"{rec_qty} {unit} ({rec_packs} karton/pack @{pack_size})"
                reason = urgency + f"Direkomendasikan pemesanan kembali sebanyak {rec_qty} {unit} untuk mencapai target stok ({int(target_stock)} {unit})."
                calc_breakdown = (
                    f"Laju={daily_rate}/hari | Lead Time={lead_time}h | Safety={safety_stock_days}h -> "
                    f"ROP = {daily_rate} x ({lead_time}+{safety_stock_days}) = {rop} | "
                    f"Kebutuhan = Target ({int(target_stock)}) - Stok Efektif ({effective_stock:g}) = {raw_need:g} -> "
                    f"Dibulatkan kemasan @{pack_size} & MOQ {moq} = {rec_qty} {unit} (Rp {est_cost:,.0f})".replace(",", ".")
                )
            else:
                rec_qty = 0
                rec_packs = 0
                est_cost = 0
                action_text = "Perlu pesan (Lengkapi data penjualan/target)"
                reason = urgency + "Namun riwayat penjualan/target stok belum tersedia sehingga jumlah pembelian tidak dipaksakan."
                calc_breakdown = f"Stok ({effective_stock:g}) <= Min Stok ({rop:g}), tetapi data penjualan kosong -> kuantitas tidak dihitung."
        elif (pd.notna(coverage_days) and coverage_days > overstock_coverage_days) or (
            pd.notna(target_stock) and effective_stock > target_stock * 1.25
        ):
            status = "HOLD / REDUCE"
            rec_qty = 0
            rec_packs = 0
            est_cost = 0
            action_text = f"0 {unit} (Tunda pembelian)"
            cov_info = f"ketahanan stok mencapai {coverage_days} hari (melebihi batas {overstock_coverage_days} hari)" if pd.notna(coverage_days) else "stok jauh melampaui target persediaan"
            reason = f"Persediaan berlebih: stok saat ini {stock:g} {unit} dengan {cov_info}. Pembelian sebaiknya ditunda atau dikurangi."
            calc_breakdown = (
                f"Stok Efektif ({effective_stock:g}) > ROP ({rop:g}) dan Coverage ({coverage_days if pd.notna(coverage_days) else '-'} hari) > "
                f"{overstock_coverage_days} hari -> Status HOLD / REDUCE."
            )
        else:
            status = "MONITOR"
            rec_qty = 0
            rec_packs = 0
            est_cost = 0
            action_text = f"0 {unit} (Belum perlu pesan)"
            oo_note = f" (termasuk {on_order:g} {unit} pesanan on-order)" if on_order > 0 else ""
            cov_note = f" dengan estimasi ketahanan {coverage_days} hari" if pd.notna(coverage_days) else ""
            reason = f"Stok efektif {effective_stock:g} {unit}{oo_note} masih berada di atas batas ROP ({rop:g} {unit}){cov_note}. Pantau pergerakan stok secara berkala."
            calc_breakdown = (
                f"Stok Efektif ({effective_stock:g}) > ROP ({rop:g}) dan belum masuk kategori overstock -> Status MONITOR."
            )

        results.append(
            {
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "category": row["category"],
                "unit": unit,
                "price": int(price),
                "current_stock": int(stock) if stock.is_integer() else stock,
                "on_order_quantity": int(on_order) if on_order.is_integer() else on_order,
                "effective_stock": int(effective_stock) if effective_stock.is_integer() else effective_stock,
                "daily_rate": daily_rate,
                "lead_time_days": lead_time,
                "rop": rop,
                "target_stock": target_stock,
                "coverage_days": coverage_days,
                "pack_size": pack_size,
                "moq": moq,
                "status": status,
                "rec_qty": rec_qty,
                "rec_packs": rec_packs,
                "est_cost": est_cost,
                "action_text": action_text,
                "reason": reason,
                "calc_breakdown": calc_breakdown,
                "stock_value": int(round(stock * price)),
            }
        )

    res_df = pd.DataFrame(results)
    status_order = {"REORDER": 0, "MONITOR": 1, "HOLD / REDUCE": 2}
    res_df["_order"] = res_df["status"].map(status_order)
    res_df = res_df.sort_values(["_order", "current_stock", "product_id"]).drop(columns=["_order"]).reset_index(drop=True)

    summary = {
        "total_sku": len(res_df),
        "reorder_count": int((res_df["status"] == "REORDER").sum()),
        "monitor_count": int((res_df["status"] == "MONITOR").sum()),
        "hold_count": int((res_df["status"] == "HOLD / REDUCE").sum()),
        "total_budget": int(res_df.loc[res_df["status"] == "REORDER", "est_cost"].sum()),
        "total_reorder_units": int(res_df.loc[res_df["status"] == "REORDER", "rec_qty"].sum()),
        "total_asset_value": int(res_df["stock_value"].sum()),
        "avg_daily_rate": round(float(res_df["daily_rate"].mean()), 1) if len(res_df) > 0 else 0.0,
        "out_of_stock_count": int((res_df["current_stock"] == 0).sum()),
        "avg_coverage_days": round(float(res_df["coverage_days"].dropna().mean()), 1) if res_df["coverage_days"].notna().any() else 0.0,
        "period_days": period_days,
        "has_sales_data": has_sales_data,
    }
    return res_df, summary
