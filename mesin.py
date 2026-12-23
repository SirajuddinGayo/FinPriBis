import pandas as pd
import re
from datetime import datetime

KOLOM_STANDAR = [
    "Tanggal",
    "Entitas",
    "Jenis",
    "Kategori",
    "Keterangan",
    "Nominal",
    "Akun_Debit",
    "Akun_Kredit",
]


def pastikan_struktur_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=KOLOM_STANDAR)

    df = df.copy()
    for col in KOLOM_STANDAR:
        if col not in df.columns:
            df[col] = ""

    df = df[KOLOM_STANDAR].copy()
    df["Tanggal"] = df["Tanggal"].astype(str).str.strip()
    df["Entitas"] = df["Entitas"].astype(str).str.strip()
    df["Jenis"] = df["Jenis"].astype(str).str.strip()
    df["Kategori"] = df["Kategori"].astype(str).str.strip()
    df["Keterangan"] = df["Keterangan"].astype(str).str.strip()
    df["Akun_Debit"] = df["Akun_Debit"].astype(str).str.strip()
    df["Akun_Kredit"] = df["Akun_Kredit"].astype(str).str.strip()

    df["Nominal"] = (
        df["Nominal"]
        .astype(str)
        .str.replace(r"[^\d.-]", "", regex=True)
        .replace("", "0")
    )
    df["Nominal"] = pd.to_numeric(df["Nominal"], errors="coerce").fillna(0.0)
    return df


def tentukan_akun_otomatis(jenis: str, kategori: str):
    jenis_l = jenis.lower()
    kat_l = kategori.lower()

    if jenis_l == "pemasukan":
        return "Kas / Bank", f"Pendapatan ({kategori})"
    elif jenis_l == "pengeluaran":
        return f"Beban ({kategori})", "Kas / Bank"
    elif jenis_l == "tambah aktiva":
        if "kas" in kat_l or "saldo awal" in kat_l:
            return "Kas / Bank", "Modal Pemilik"
        return f"Aktiva Tetap ({kategori})", "Kas / Bank"
    elif jenis_l == "tambah hutang":
        return "Kas / Bank", f"Hutang ({kategori})"
    elif jenis_l == "bayar hutang":
        return f"Hutang ({kategori})", "Kas / Bank"
    elif jenis_l == "tambah modal":
        return "Kas / Bank", "Modal Pemilik"
    else:
        return "Kas / Bank", "Penyesuaian"


def ekstrak_teks_transaksi(teks: str, daftar_entitas: list):
    teks_asli = teks.strip()
    teks_l = teks_asli.lower()

    # Deteksi Nominal (mendukung jt/juta, rb/ribu, k, atau angka langsung)
    nominal = 0.0
    pola_angka = re.findall(
        r"(\d+(?:[.,]\d+)?)\s*(jt|juta|rb|ribu|k)?", teks_l
    )
    kandidat = []
    for num_str, satuan in pola_angka:
        clean_num = num_str.replace(".", "").replace(",", ".")
        try:
            val = float(clean_num)
            if satuan in ["jt", "juta"]:
                val *= 1_000_000
            elif satuan in ["rb", "ribu", "k"]:
                val *= 1_000
            if val >= 100:
                kandidat.append(val)
        except ValueError:
            continue

    if kandidat:
        nominal = max(kandidat)

    # Deteksi Entitas
    entitas_terpilih = daftar_entitas[0] if daftar_entitas else "Pribadi"
    for ent in daftar_entitas:
        if ent.lower() in teks_l:
            entitas_terpilih = ent
            break

    # Deteksi Jenis Transaksi
    kata_hutang_baru = ["pinjam", "hutang baru", "utang baru", "kredit masuk", "pinjaman"]
    kata_bayar_hutang = ["bayar hutang", "bayar utang", "cicilan", "angsuran", "pelunasan"]
    kata_aktiva = ["beli aset", "beli alat", "beli peralatan", "inventaris", "aktiva", "beli mesin", "beli laptop", "beli motor", "beli mobil"]
    kata_modal = ["setor modal", "suntik modal", "modal awal", "saldo awal"]
    kata_masuk = ["terima", "masuk", "jual", "penjualan", "omzet", "pendapatan", "gaji masuk", "transfer masuk", "dapat", "laku"]

    if any(k in teks_l for k in kata_bayar_hutang):
        jenis = "Bayar Hutang"
    elif any(k in teks_l for k in kata_hutang_baru):
        jenis = "Tambah Hutang"
    elif any(k in teks_l for k in kata_aktiva):
        jenis = "Tambah Aktiva"
    elif any(k in teks_l for k in kata_modal):
        jenis = "Tambah Modal"
    elif any(k in teks_l for k in kata_masuk):
        jenis = "Pemasukan"
    else:
        jenis = "Pengeluaran"

    return {
        "tanggal": datetime.now().strftime("%Y-%m-%d"),
        "entitas": entitas_terpilih,
        "jenis": jenis,
        "nominal": nominal,
        "keterangan": teks_asli,
    }


def hitung_laba_rugi(df: pd.DataFrame, filter_entitas: str = "Semua"):
    df = pastikan_struktur_df(df)
    if filter_entitas != "Semua":
        df = df[df["Entitas"] == filter_entitas]

    df_masuk = df[df["Jenis"] == "Pemasukan"]
    df_keluar = df[df["Jenis"] == "Pengeluaran"]

    total_pendapatan = df_masuk["Nominal"].sum()
    total_beban = df_keluar["Nominal"].sum()
    laba_bersih = total_pendapatan - total_beban

    rincian_masuk = (
        df_masuk.groupby("Kategori")["Nominal"].sum().reset_index()
        if not df_masuk.empty
        else pd.DataFrame(columns=["Kategori", "Nominal"])
    )
    rincian_keluar = (
        df_keluar.groupby("Kategori")["Nominal"].sum().reset_index()
        if not df_keluar.empty
        else pd.DataFrame(columns=["Kategori", "Nominal"])
    )

    return {
        "total_pendapatan": total_pendapatan,
        "total_beban": total_beban,
        "laba_bersih": laba_bersih,
        "rincian_masuk": rincian_masuk,
        "rincian_keluar": rincian_keluar,
    }


def hitung_arus_kas(df: pd.DataFrame, filter_entitas: str = "Semua"):
    df = pastikan_struktur_df(df)
    if filter_entitas != "Semua":
        df = df[df["Entitas"] == filter_entitas]

    # Operasional
    kas_masuk_op = df[df["Jenis"] == "Pemasukan"]["Nominal"].sum()
    kas_keluar_op = df[df["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    arus_operasional = kas_masuk_op - kas_keluar_op

    # Investasi (Pembelian Aktiva Tetap non-kas)
    beli_aktiva = df[
        (df["Jenis"] == "Tambah Aktiva")
        & (~df["Kategori"].str.lower().str.contains("kas|saldo awal", na=False))
    ]["Nominal"].sum()
    arus_investasi = -beli_aktiva

    # Pendanaan (Modal + Hutang Baru - Bayar Hutang + Saldo Awal Kas)
    saldo_awal_kas = df[
        (df["Jenis"] == "Tambah Aktiva")
        & (df["Kategori"].str.lower().str.contains("kas|saldo awal", na=False))
    ]["Nominal"].sum()
    tambah_modal = df[df["Jenis"] == "Tambah Modal"]["Nominal"].sum()
    tambah_hutang = df[df["Jenis"] == "Tambah Hutang"]["Nominal"].sum()
    bayar_hutang = df[df["Jenis"] == "Bayar Hutang"]["Nominal"].sum()

    arus_pendanaan = (saldo_awal_kas + tambah_modal + tambah_hutang) - bayar_hutang
    saldo_kas_akhir = arus_operasional + arus_investasi + arus_pendanaan

    return {
        "kas_masuk_op": kas_masuk_op,
        "kas_keluar_op": kas_keluar_op,
        "arus_operasional": arus_operasional,
        "arus_investasi": arus_investasi,
        "arus_pendanaan": arus_pendanaan,
        "saldo_kas_akhir": saldo_kas_akhir,
    }


def hitung_neraca(df: pd.DataFrame, filter_entitas: str = "Semua"):
    df = pastikan_struktur_df(df)
    if filter_entitas != "Semua":
        df = df[df["Entitas"] == filter_entitas]

    arus = hitung_arus_kas(df, "Semua")
    kas_dan_bank = arus["saldo_kas_akhir"]

    # Aktiva Tetap / Non-Kas
    df_aktiva_tetap = df[
        (df["Jenis"] == "Tambah Aktiva")
        & (~df["Kategori"].str.lower().str.contains("kas|saldo awal", na=False))
    ]
    total_aktiva_tetap = df_aktiva_tetap["Nominal"].sum()
    rincian_aktiva = (
        df_aktiva_tetap.groupby("Kategori")["Nominal"].sum().reset_index()
        if not df_aktiva_tetap.empty
        else pd.DataFrame(columns=["Kategori", "Nominal"])
    )

    total_aktiva = kas_dan_bank + total_aktiva_tetap

    # Kewajiban / Hutang
    df_hutang_masuk = df[df["Jenis"] == "Tambah Hutang"]
    df_hutang_bayar = df[df["Jenis"] == "Bayar Hutang"]

    hutang_per_kat = {}
    for _, r in df_hutang_masuk.iterrows():
        k = r["Kategori"] or "Hutang Usaha"
        hutang_per_kat[k] = hutang_per_kat.get(k, 0.0) + float(r["Nominal"])
    for _, r in df_hutang_bayar.iterrows():
        k = r["Kategori"] or "Hutang Usaha"
        hutang_per_kat[k] = hutang_per_kat.get(k, 0.0) - float(r["Nominal"])

    rincian_hutang = pd.DataFrame(
        [{"Kategori": k, "Nominal": v} for k, v in hutang_per_kat.items() if v != 0]
    )
    if rincian_hutang.empty:
        rincian_hutang = pd.DataFrame(columns=["Kategori", "Nominal"])

    total_hutang = sum(hutang_per_kat.values())

    # Modal & Laba Ditahan
    saldo_awal_kas = df[
        (df["Jenis"] == "Tambah Aktiva")
        & (df["Kategori"].str.lower().str.contains("kas|saldo awal", na=False))
    ]["Nominal"].sum()
    modal_disetor = df[df["Jenis"] == "Tambah Modal"]["Nominal"].sum() + saldo_awal_kas

    lr = hitung_laba_rugi(df, "Semua")
    laba_berjalan = lr["laba_bersih"]

    total_ekuitas = modal_disetor + laba_berjalan
    total_pasiva = total_hutang + total_ekuitas

    return {
        "kas_dan_bank": kas_dan_bank,
        "total_aktiva_tetap": total_aktiva_tetap,
        "rincian_aktiva": rincian_aktiva,
        "total_aktiva": total_aktiva,
        "total_hutang": total_hutang,
        "rincian_hutang": rincian_hutang,
        "modal_disetor": modal_disetor,
        "laba_berjalan": laba_berjalan,
        "total_ekuitas": total_ekuitas,
        "total_pasiva": total_pasiva,
    }
