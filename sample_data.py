import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def get_simulation_master() -> pd.DataFrame:
    """Dataset simulasi 15 SKU produk harian DelapanMart (sesuai temuan & screenshot Minggu 11)."""
    data = [
        {
            "product_id": "BRG-001",
            "product_name": "Air Mineral 600ml",
            "category": "Minuman",
            "current_stock": 6,
            "unit": "Botol",
            "price": 2500,
            "min_stock": 20,
            "lead_time_days": 2,
            "target_stock": 60,
            "pack_size": 24,
            "moq": 24,
        },
        {
            "product_id": "BRG-002",
            "product_name": "Roti Tawar Gandum",
            "category": "Roti & Kue",
            "current_stock": 0,
            "unit": "Bungkus",
            "price": 12000,
            "min_stock": 10,
            "lead_time_days": 1,
            "target_stock": 25,
            "pack_size": 5,
            "moq": 5,
        },
        {
            "product_id": "BRG-003",
            "product_name": "Keripik Singkong Balado",
            "category": "Camilan",
            "current_stock": 18,
            "unit": "Bungkus",
            "price": 5000,
            "min_stock": 15,
            "lead_time_days": 3,
            "target_stock": 40,
            "pack_size": 10,
            "moq": 10,
        },
        {
            "product_id": "BRG-004",
            "product_name": "Rokok Surya 16",
            "category": "Rokok",
            "current_stock": 8,
            "unit": "Bungkus",
            "price": 32000,
            "min_stock": 20,
            "lead_time_days": 2,
            "target_stock": 50,
            "pack_size": 10,
            "moq": 10,
        },
        {
            "product_id": "BRG-005",
            "product_name": "Susu UHT Cokelat 250ml",
            "category": "Minuman",
            "current_stock": 14,
            "unit": "Kotak",
            "price": 5500,
            "min_stock": 15,
            "lead_time_days": 3,
            "target_stock": 35,
            "pack_size": 12,
            "moq": 12,
        },
        {
            "product_id": "BRG-006",
            "product_name": "Minyak Goreng 2L",
            "category": "Kebutuhan Pokok",
            "current_stock": 22,
            "unit": "Pouch",
            "price": 34000,
            "min_stock": 12,
            "lead_time_days": 4,
            "target_stock": 30,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-007",
            "product_name": "Beras Premium 5kg",
            "category": "Kebutuhan Pokok",
            "current_stock": 85,
            "unit": "Karung",
            "price": 72000,
            "min_stock": 15,
            "lead_time_days": 5,
            "target_stock": 40,
            "pack_size": 1,
            "moq": 5,
        },
        {
            "product_id": "BRG-008",
            "product_name": "Sabun Cair Refill 450ml",
            "category": "Perawatan Pribadi",
            "current_stock": 30,
            "unit": "Pouch",
            "price": 18500,
            "min_stock": 8,
            "lead_time_days": 3,
            "target_stock": 25,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-009",
            "product_name": "Mie Instan Goreng",
            "category": "Kebutuhan Pokok",
            "current_stock": 45,
            "unit": "Bungkus",
            "price": 3200,
            "min_stock": 40,
            "lead_time_days": 2,
            "target_stock": 120,
            "pack_size": 40,
            "moq": 40,
        },
        {
            "product_id": "BRG-010",
            "product_name": "Kopi Sachet Renceng",
            "category": "Minuman",
            "current_stock": 28,
            "unit": "Renceng",
            "price": 14000,
            "min_stock": 10,
            "lead_time_days": 3,
            "target_stock": 30,
            "pack_size": 5,
            "moq": 5,
        },
        {
            "product_id": "BRG-011",
            "product_name": "Biskuit Cokelat Kaleng",
            "category": "Camilan",
            "current_stock": 42,
            "unit": "Kaleng",
            "price": 28000,
            "min_stock": 8,
            "lead_time_days": 4,
            "target_stock": 20,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-012",
            "product_name": "Shampoo Botol 170ml",
            "category": "Perawatan Pribadi",
            "current_stock": 16,
            "unit": "Botol",
            "price": 16500,
            "min_stock": 8,
            "lead_time_days": 3,
            "target_stock": 24,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-013",
            "product_name": "Pembersih Lantai 750ml",
            "category": "Kebersihan Rumah",
            "current_stock": 15,
            "unit": "Pouch",
            "price": 13500,
            "min_stock": 8,
            "lead_time_days": 3,
            "target_stock": 24,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-014",
            "product_name": "Teh Celup 25s",
            "category": "Minuman",
            "current_stock": 12,
            "unit": "Kotak",
            "price": 7500,
            "min_stock": 8,
            "lead_time_days": 2,
            "target_stock": 24,
            "pack_size": 6,
            "moq": 6,
        },
        {
            "product_id": "BRG-015",
            "product_name": "Minuman Isotonik 500ml",
            "category": "Minuman",
            "current_stock": 2,
            "unit": "Botol",
            "price": 6000,
            "min_stock": 12,
            "lead_time_days": 2,
            "target_stock": 48,
            "pack_size": 12,
            "moq": 12,
        },
    ]
    return pd.DataFrame(data)


def get_simulation_sales() -> pd.DataFrame:
    """Riwayat penjualan simulasi 30 hari kalender untuk menghasilkan laju harian realistis."""
    daily_rates = {
        "BRG-001": 12.1,
        "BRG-002": 7.9,
        "BRG-003": 4.2,
        "BRG-004": 9.1,
        "BRG-005": 3.6,
        "BRG-006": 2.0,
        "BRG-007": 0.5,
        "BRG-008": 1.2,
        "BRG-009": 15.2,
        "BRG-010": 1.6,
        "BRG-011": 0.6,
        "BRG-012": 1.3,
        "BRG-013": 1.4,
        "BRG-014": 1.5,
        "BRG-015": 4.8,
    }
    rng = np.random.default_rng(42)
    base_date = datetime(2026, 11, 1)
    rows = []
    for pid, rate in daily_rates.items():
        target_total = int(round(rate * 30))
        raw = rng.poisson(lam=max(rate, 0.2), size=30)
        if raw.sum() == 0:
            raw[0] = max(1, target_total)
        scaled = np.round(raw * (target_total / raw.sum())).astype(int)
        diff = target_total - scaled.sum()
        scaled[0] = max(0, scaled[0] + diff)
        for day_idx in range(30):
            qty = int(scaled[day_idx])
            if qty > 0:
                rows.append(
                    {
                        "product_id": pid,
                        "quantity": qty,
                        "sale_date": (base_date + timedelta(days=day_idx)).strftime("%Y-%m-%d"),
                    }
                )
    return pd.DataFrame(rows)


def get_simulation_on_order() -> pd.DataFrame:
    """Pesanan on-order simulasi."""
    return pd.DataFrame(
        [
            {"product_id": "BRG-008", "on_order_quantity": 20},
            {"product_id": "BRG-009", "on_order_quantity": 40},
        ]
    )


def get_six_test_scenarios() -> dict:
    """6 Skenario Uji (2 REORDER, 2 MONITOR, 2 HOLD / REDUCE + kasus data transaksi tidak lengkap)."""
    master = pd.DataFrame(
        [
            # 2 Skenario REORDER
            {
                "product_id": "UJI-R1",
                "product_name": "[Skenario REORDER 1] Air Botol 600ml (Stok Kritis)",
                "category": "Minuman",
                "current_stock": 5,
                "unit": "Botol",
                "price": 3000,
                "min_stock": 18,
                "lead_time_days": 2,
                "target_stock": 60,
                "pack_size": 24,
                "moq": 24,
            },
            {
                "product_id": "UJI-R2",
                "product_name": "[Skenario REORDER 2] Roti Cokelat (Stok Habis 0)",
                "category": "Roti & Kue",
                "current_stock": 0,
                "unit": "Bungkus",
                "price": 8000,
                "min_stock": 10,
                "lead_time_days": 1,
                "target_stock": 30,
                "pack_size": 5,
                "moq": 5,
            },
            # 2 Skenario MONITOR
            {
                "product_id": "UJI-M1",
                "product_name": "[Skenario MONITOR 1] Camilan Sekolah (Stok Aman Terkendali)",
                "category": "Camilan",
                "current_stock": 32,
                "unit": "Bungkus",
                "price": 2000,
                "min_stock": 12,
                "lead_time_days": 2,
                "target_stock": 40,
                "pack_size": 10,
                "moq": 10,
            },
            {
                "product_id": "UJI-M2",
                "product_name": "[Skenario MONITOR 2] Mie Cup (Stok Tipis tapi Ada On-Order)",
                "category": "Kebutuhan Pokok",
                "current_stock": 10,
                "unit": "Cup",
                "price": 5000,
                "min_stock": 15,
                "lead_time_days": 2,
                "target_stock": 45,
                "pack_size": 12,
                "moq": 12,
            },
            # 2 Skenario HOLD / REDUCE
            {
                "product_id": "UJI-H1",
                "product_name": "[Skenario HOLD 1] Beras 5kg (Overstock / Coverage Panjang)",
                "category": "Kebutuhan Pokok",
                "current_stock": 90,
                "unit": "Karung",
                "price": 72000,
                "min_stock": 15,
                "lead_time_days": 4,
                "target_stock": 35,
                "pack_size": 1,
                "moq": 5,
            },
            {
                "product_id": "UJI-H2",
                "product_name": "[Skenario HOLD 2] Sirup Botol (Tanpa Riwayat Penjualan / Terhapus)",
                "category": "Minuman",
                "current_stock": 40,
                "unit": "Botol",
                "price": 19000,
                "min_stock": 10,
                "lead_time_days": 3,
                "target_stock": 25,
                "pack_size": 6,
                "moq": 6,
            },
        ]
    )

    sales_rates = {
        "UJI-R1": 10.0,  # ROP = 10*(2+2)=40 -> stok 5 <= 40 -> REORDER
        "UJI-R2": 8.0,   # ROP = 8*(1+2)=24 -> stok 0 <= 24 -> REORDER
        "UJI-M1": 3.0,   # ROP = 3*(2+2)=12 -> stok 32 > 12, coverage 10.7d -> MONITOR
        "UJI-M2": 4.0,   # ROP = 4*(2+2)=16 -> stok 10 + on_order 24 = 34 > 16 -> MONITOR
        "UJI-H1": 0.6,   # ROP = 0.6*(4+2)=3.6 -> stok 90, coverage 150d > 30d -> HOLD / REDUCE
        # UJI-H2 sengaja tidak punya data penjualan (simulasi data transaksi terhapus)
    }

    base_date = datetime(2026, 11, 1)
    sales_rows = []
    for pid, rate in sales_rates.items():
        total_qty = int(round(rate * 30))
        per_day = total_qty // 30
        rem = total_qty % 30
        for d in range(30):
            q = per_day + (1 if d < rem else 0)
            if q > 0:
                sales_rows.append(
                    {
                        "product_id": pid,
                        "quantity": q,
                        "sale_date": (base_date + timedelta(days=d)).strftime("%Y-%m-%d"),
                    }
                )

    on_order = pd.DataFrame([{"product_id": "UJI-M2", "on_order_quantity": 24}])
    return {
        "master": master,
        "sales": pd.DataFrame(sales_rows),
        "on_order": on_order,
    }
