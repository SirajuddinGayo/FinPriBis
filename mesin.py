import pandas as pd
import io

KATEGORI_DEFAULT = [
    "Penjualan / Pendapatan Usaha",
    "Pendapatan Gaji / Honor",
    "Pendapatan Lain-lain",
    "Modal Disetor / Investasi Awal",
    "HPP / Bahan Baku",
    "Beban Operasional & Belanja Harian",
    "Beban Gaji & Upah",
    "Beban Bagi Hasil",
    "Beban Sewa & Utilitas",
    "Aset Tetap / Properti",
    "Piutang Usaha",
    "Hutang / Pinjaman",
    "Pembayaran Hutang",
    "Prive / Penarikan Pribadi"
]

ENTITAS_DEFAULT = [
    "Pribadi SirGayo",
    "SirGayo Coffee",
    "Unit Usaha Lainnya"
]

def bersihkan_dataframe(df):
    kolom_wajib = ["ID", "Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]
    if df is None or df.empty:
        return pd.DataFrame(columns=kolom_wajib)
    
    for col in kolom_wajib:
        if col not in df.columns:
            df[col] = ""
            
    df = df[kolom_wajib].copy()
    df["ID"] = df["ID"].astype(str).str.strip()
    df["Tanggal"] = pd.to_datetime(df["Tanggal"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["Tanggal"] = df["Tanggal"].fillna(pd.Timestamp.today().strftime("%Y-%m-%d"))
    df["Entitas"] = df["Entitas"].astype(str).str.strip()
    df["Jenis"] = df["Jenis"].astype(str).str.strip()
    df["Kategori"] = df["Kategori"].astype(str).str.strip()
    df["Keterangan"] = df["Keterangan"].astype(str).str.strip()
    df["Nominal"] = pd.to_numeric(df["Nominal"], errors="coerce").fillna(0.0)
    return df

def filter_entitas(df, entitas_pilihan):
    if entitas_pilihan == "Gabungan (Semua Entitas)" or not entitas_pilihan:
        return df.copy()
    return df[df["Entitas"] == entitas_pilihan].copy()

def hitung_laba_rugi(df, entitas_pilihan="Gabungan (Semua Entitas)", tgl_mulai=None, tgl_akhir=None):
    data = filter_entitas(df, entitas_pilihan)
    if tgl_mulai:
        data = data[data["Tanggal"] >= str(tgl_mulai)]
    if tgl_akhir:
        data = data[data["Tanggal"] <= str(tgl_akhir)]

    kat_neraca = [
        "Modal Disetor / Investasi Awal",
        "Aset Tetap / Properti",
        "Piutang Usaha",
        "Hutang / Pinjaman",
        "Pembayaran Hutang",
        "Prive / Penarikan Pribadi"
    ]

    df_pendapatan = data[
        (data["Jenis"] == "Pemasukan") & (~data["Kategori"].isin(kat_neraca))
    ]
    df_beban = data[
        (data["Jenis"] == "Pengeluaran") & (~data["Kategori"].isin(kat_neraca))
    ]

    rincian_pendapatan = df_pendapatan.groupby("Kategori")["Nominal"].sum().reset_index()
    rincian_beban = df_beban.groupby("Kategori")["Nominal"].sum().reset_index()

    total_pendapatan = df_pendapatan["Nominal"].sum()
    total_beban = df_beban["Nominal"].sum()
    laba_bersih = total_pendapatan - total_beban

    return {
        "rincian_pendapatan": rincian_pendapatan,
        "rincian_beban": rincian_beban,
        "total_pendapatan": total_pendapatan,
        "total_beban": total_beban,
        "laba_bersih": laba_bersih
    }

def hitung_arus_kas(df, entitas_pilihan="Gabungan (Semua Entitas)", tgl_mulai=None, tgl_akhir=None):
    data = filter_entitas(df, entitas_pilihan)
    if tgl_mulai:
        data = data[data["Tanggal"] >= str(tgl_mulai)]
    if tgl_akhir:
        data = data[data["Tanggal"] <= str(tgl_akhir)]

    kat_investasi = ["Aset Tetap / Properti"]
    kat_pendanaan = [
        "Modal Disetor / Investasi Awal",
        "Hutang / Pinjaman",
        "Pembayaran Hutang",
        "Prive / Penarikan Pribadi"
    ]

    op_masuk = data[(data["Jenis"] == "Pemasukan") & (~data["Kategori"].isin(kat_investasi + kat_pendanaan))]["Nominal"].sum()
    op_keluar = data[(data["Jenis"] == "Pengeluaran") & (~data["Kategori"].isin(kat_investasi + kat_pendanaan))]["Nominal"].sum()
    kas_operasi = op_masuk - op_keluar

    inv_masuk = data[(data["Jenis"] == "Pemasukan") & (data["Kategori"].isin(kat_investasi))]["Nominal"].sum()
    inv_keluar = data[(data["Jenis"] == "Pengeluaran") & (data["Kategori"].isin(kat_investasi))]["Nominal"].sum()
    kas_investasi = inv_masuk - inv_keluar

    dan_masuk = data[(data["Jenis"] == "Pemasukan") & (data["Kategori"].isin(kat_pendanaan))]["Nominal"].sum()
    dan_keluar = data[(data["Jenis"] == "Pengeluaran") & (data["Kategori"].isin(kat_pendanaan))]["Nominal"].sum()
    kas_pendanaan = dan_masuk - dan_keluar

    kenaikan_kas = kas_operasi + kas_investasi + kas_pendanaan

    return {
        "op_masuk": op_masuk,
        "op_keluar": op_keluar,
        "kas_operasi": kas_operasi,
        "inv_masuk": inv_masuk,
        "inv_keluar": inv_keluar,
        "kas_investasi": kas_investasi,
        "dan_masuk": dan_masuk,
        "dan_keluar": dan_keluar,
        "kas_pendanaan": kas_pendanaan,
        "kenaikan_kas": kenaikan_kas
    }

def hitung_neraca(df, entitas_pilihan="Gabungan (Semua Entitas)", per_tanggal=None):
    data = filter_entitas(df, entitas_pilihan)
    if per_tanggal:
        data = data[data["Tanggal"] <= str(per_tanggal)]

    total_masuk = data[data["Jenis"] == "Pemasukan"]["Nominal"].sum()
    total_keluar = data[data["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    kas_setara_kas = total_masuk - total_keluar

    piutang_keluar = data[(data["Jenis"] == "Pengeluaran") & (data["Kategori"] == "Piutang Usaha")]["Nominal"].sum()
    piutang_masuk = data[(data["Jenis"] == "Pemasukan") & (data["Kategori"] == "Piutang Usaha")]["Nominal"].sum()
    piutang_usaha = max(0.0, piutang_keluar - piutang_masuk)

    df_aset_tetap = data[data["Kategori"] == "Aset Tetap / Properti"].copy()
    aset_beli = df_aset_tetap[df_aset_tetap["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    aset_jual = df_aset_tetap[df_aset_tetap["Jenis"] == "Pemasukan"]["Nominal"].sum()
    aset_tetap = max(0.0, aset_beli - aset_jual)

    total_aset = kas_setara_kas + piutang_usaha + aset_tetap

    hutang_tambah = data[(data["Jenis"] == "Pemasukan") & (data["Kategori"] == "Hutang / Pinjaman")]["Nominal"].sum()
    hutang_bayar = data[(data["Jenis"] == "Pengeluaran") & (data["Kategori"].isin(["Hutang / Pinjaman", "Pembayaran Hutang"]))]["Nominal"].sum()
    total_hutang = max(0.0, hutang_tambah - hutang_bayar)

    modal_masuk = data[(data["Jenis"] == "Pemasukan") & (data["Kategori"] == "Modal Disetor / Investasi Awal")]["Nominal"].sum()
    prive_keluar = data[(data["Jenis"] == "Pengeluaran") & (data["Kategori"] == "Prive / Penarikan Pribadi")]["Nominal"].sum()
    modal_bersih = modal_masuk - prive_keluar

    lr_kumulatif = hitung_laba_rugi(data, "Gabungan (Semua Entitas)", None, per_tanggal)
    laba_ditahan = lr_kumulatif["laba_bersih"]

    total_ekuitas = modal_bersih + laba_ditahan
    total_pasiva = total_hutang + total_ekuitas

    return {
        "kas_setara_kas": kas_setara_kas,
        "piutang_usaha": piutang_usaha,
        "aset_tetap": aset_tetap,
        "rincian_aset_tetap": df_aset_tetap[df_aset_tetap["Jenis"] == "Pengeluaran"][["Tanggal", "Entitas", "Keterangan", "Nominal"]],
        "total_aset": total_aset,
        "total_hutang": total_hutang,
        "modal_bersih": modal_bersih,
        "laba_ditahan": laba_ditahan,
        "total_ekuitas": total_ekuitas,
        "total_pasiva": total_pasiva
    }

def ekspor_neraca_excel(neraca_data, entitas_pilihan, per_tanggal):
    ringkasan = pd.DataFrame([
        {"Pos Neraca": "ASET LANCAR", "Nominal (Rp)": ""},
        {"Pos Neraca": "  Kas dan Setara Kas", "Nominal (Rp)": neraca_data["kas_setara_kas"]},
        {"Pos Neraca": "  Piutang Usaha", "Nominal (Rp)": neraca_data["piutang_usaha"]},
        {"Pos Neraca": "ASET TETAP", "Nominal (Rp)": ""},
        {"Pos Neraca": "  Aset Tetap & Properti", "Nominal (Rp)": neraca_data["aset_tetap"]},
        {"Pos Neraca": "TOTAL ASET (AKTIVA)", "Nominal (Rp)": neraca_data["total_aset"]},
        {"Pos Neraca": "", "Nominal (Rp)": ""},
        {"Pos Neraca": "LIABILITAS (HUTANG)", "Nominal (Rp)": ""},
        {"Pos Neraca": "  Hutang / Pinjaman", "Nominal (Rp)": neraca_data["total_hutang"]},
        {"Pos Neraca": "EKUITAS (MODAL)", "Nominal (Rp)": ""},
        {"Pos Neraca": "  Modal Disetor Bersih", "Nominal (Rp)": neraca_data["modal_bersih"]},
        {"Pos Neraca": "  Laba Ditahan / Laba Berjalan", "Nominal (Rp)": neraca_data["laba_ditahan"]},
        {"Pos Neraca": "TOTAL LIABILITAS & EKUITAS", "Nominal (Rp)": neraca_data["total_pasiva"]},
    ])
    try:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            ringkasan.to_excel(writer, sheet_name="Neraca", index=False)
            if not neraca_data["rincian_aset_tetap"].empty:
                neraca_data["rincian_aset_tetap"].to_excel(writer, sheet_name="Rincian_Aset_Tetap", index=False)
        return output.getvalue(), "xlsx"
    except ModuleNotFoundError:
        csv_bytes = ringkasan.to_csv(index=False).encode("utf-8-sig")
        return csv_bytes, "csv"
