import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import io
import mesin

st.set_page_config(
    page_title="LAPORAN KEUANGAN LENGKAP SIRGAYO",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    h1 {
        font-size: 1.65rem !important;
        font-weight: 800 !important;
        color: #0F4C81;
        margin-bottom: 0.2rem !important;
    }
    .sub-judul {
        font-size: 0.92rem;
        color: #555;
        margin-bottom: 1rem;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.25rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

NAMA_SPREADSHEET = "KasTerpadu_DB"
TAB_TRANSAKSI = "Sheet1"
TAB_PENGATURAN = "Pengaturan"

DEFAULT_ENTITAS = ["Pribadi", "Usaha 1", "Usaha 2"]
DEFAULT_KATEGORI = [
    "Penjualan Produk",
    "Jasa / Proyek",
    "Bahan Baku",
    "Operasional & Listrik",
    "Gaji Karyawan",
    "Bagi Hasil",
    "Konsumsi Pribadi",
    "Transportasi",
    "Peralatan & Mesin",
    "Kendaraan",
    "Saldo Awal Kas",
    "Pinjaman Bank",
    "Hutang Pemasok",
    "Modal Pemilik",
]


@st.cache_resource
def get_gspread_client():
    scopes = [
        "https://googleapis.com",
        "https://googleapis.com",
    ]
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    return gspread.authorize(creds)


def buka_spreadsheet():
    client = get_gspread_client()
    return client.open(NAMA_SPREADSHEET)


def muat_data_transaksi() -> pd.DataFrame:
    try:
        sh = buka_spreadsheet()
        ws = sh.worksheet(TAB_TRANSAKSI)
        records = ws.get_all_records()
        if not records:
            return pd.DataFrame(columns=mesin.KOLOM_STANDAR)
        df = pd.DataFrame(records)
        return mesin.pastikan_struktur_df(df)
    except Exception as e:
        st.error(f"Gagal memuat data transaksi: {e}")
        return pd.DataFrame(columns=mesin.KOLOM_STANDAR)


def simpan_semua_transaksi(df: pd.DataFrame):
    sh = buka_spreadsheet()
    ws = sh.worksheet(TAB_TRANSAKSI)
    df_clean = mesin.pastikan_struktur_df(df)
    ws.clear()
    rows = [mesin.KOLOM_STANDAR] + df_clean.values.tolist()
    ws.update("A1", rows)


def muat_pengaturan():
    try:
        sh = buka_spreadsheet()
        try:
            ws = sh.worksheet(TAB_PENGATURAN)
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(title=TAB_PENGATURAN, rows=100, cols=5)
            ws.update("A1", [["Tipe", "Nama"]])
            init_rows = [["Entitas", e] for e in DEFAULT_ENTITAS] + [
                ["Kategori", k] for k in DEFAULT_KATEGORI
            ]
            ws.update("A2", init_rows)

        records = ws.get_all_records()
        if not records:
            return DEFAULT_ENTITAS.copy(), DEFAULT_KATEGORI.copy()

        df_p = pd.DataFrame(records)
        entitas = (
            df_p[df_p["Tipe"] == "Entitas"]["Nama"]
            .astype(str)
            .str.strip()
            .tolist()
        )
        kategori = (
            df_p[df_p["Tipe"] == "Kategori"]["Nama"]
            .astype(str)
            .str.strip()
            .tolist()
        )
        if not entitas:
            entitas = DEFAULT_ENTITAS.copy()
        if not kategori:
            kategori = DEFAULT_KATEGORI.copy()
        return entitas, kategori
    except Exception as e:
        st.warning(f"Menggunakan pengaturan default ({e})")
        return DEFAULT_ENTITAS.copy(), DEFAULT_KATEGORI.copy()


def simpan_pengaturan(daftar_entitas: list, daftar_kategori: list):
    sh = buka_spreadsheet()
    ws = sh.worksheet(TAB_PENGATURAN)
    ws.clear()
    rows = [["Tipe", "Nama"]]
    for e in daftar_entitas:
        if str(e).strip():
            rows.append(["Entitas", str(e).strip()])
    for k in daftar_kategori:
        if str(k).strip():
            rows.append(["Kategori", str(k).strip()])
    ws.update("A1", rows)


def format_rp(angka: float) -> str:
    return f"Rp {angka:,.0f}".replace(",", ".")


if "df_transaksi" not in st.session_state:
    st.session_state.df_transaksi = muat_data_transaksi()

if "daftar_entitas" not in st.session_state or "daftar_kategori" not in st.session_state:
    ent, kat = muat_pengaturan()
    st.session_state.daftar_entitas = ent
    st.session_state.daftar_kategori = kat


def refresh_semua_data():
    st.session_state.df_transaksi = muat_data_transaksi()
    ent, kat = muat_pengaturan()
    st.session_state.daftar_entitas = ent
    st.session_state.daftar_kategori = kat


col_title, col_sync = st.columns([4, 1])
with col_title:
    st.title("LAPORAN KEUANGAN LENGKAP SIRGAYO")
    st.markdown(
        '<div class="sub-judul">Sistem Akuntansi Terpadu Pribadi & Multi-Usaha • Cloud Sync</div>',
        unsafe_allow_html=True,
    )
with col_sync:
    if st.button("🔄 Sinkronkan", use_container_width=True):
        refresh_semua_data()
        st.toast("Data berhasil disinkronkan dari Google Sheets!", icon="✅")

df_tx = st.session_state.df_transaksi
daftar_entitas = st.session_state.daftar_entitas
daftar_kategori = st.session_state.daftar_kategori

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "📝 Jurnal & Edit",
        "🏦 Aktiva & Hutang",
        "📊 Laporan Lengkap",
        "🤝 Bagi Hasil",
        "💼 Penggajian",
    ]
)

with tab1:
    st.subheader("1. Input Transaksi Cepat (Suara / Teks / Manual)")

    with st.expander("🎙️ Ekstrak Otomatis dari Ketikan / Dikte Suara HP", expanded=False):
        teks_cepat = st.text_input(
            "Ketik atau gunakan mikrofon keyboard HP:",
            placeholder="Contoh: Usaha 1 jual kopi 450rb atau Pribadi beli bensin 50rb",
        )
        if st.button("⚡ Ekstrak ke Form Input"):
            if teks_cepat.strip():
                hasil = mesin.ekstrak_teks_transaksi(teks_cepat, daftar_entitas)
                st.session_state["prefill_entitas"] = hasil["entitas"]
                st.session_state["prefill_jenis"] = hasil["jenis"]
                st.session_state["prefill_nominal"] = float(hasil["nominal"])
                st.session_state["prefill_ket"] = hasil["keterangan"]
                st.success(
                    f"Terdeteksi: {hasil['jenis']} | {hasil['entitas']} | {format_rp(hasil['nominal'])}"
                )

    with st.form("form_input_transaksi", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            tgl_input = st.date_input("Tanggal", value=datetime.now())
            idx_ent = 0
            if "prefill_entitas" in st.session_state and st.session_state["prefill_entitas"] in daftar_entitas:
                idx_ent = daftar_entitas.index(st.session_state["prefill_entitas"])
            entitas_input = st.selectbox("Unit Usaha / Pribadi", daftar_entitas, index=idx_ent)

        with c2:
            opsi_jenis = [
                "Pemasukan",
                "Pengeluaran",
                "Tambah Aktiva",
                "Tambah Hutang",
                "Bayar Hutang",
                "Tambah Modal",
            ]
            idx_jns = 0
            if "prefill_jenis" in st.session_state and st.session_state["prefill_jenis"] in opsi_jenis:
                idx_jns = opsi_jenis.index(st.session_state["prefill_jenis"])
            jenis_input = st.selectbox("Jenis Transaksi", opsi_jenis, index=idx_jns)
            kategori_input = st.selectbox("Kategori Akun", daftar_kategori)

        c3, c4 = st.columns(2)
        with c3:
            def_nom = st.session_state.get("prefill_nominal", 0.0)
            nominal_input = st.number_input(
                "Nominal (Rp)", min_value=0.0, step=10000.0, value=float(def_nom)
            )
        with c4:
            def_ket = st.session_state.get("prefill_ket", "")
            ket_input = st.text_input(
                "Keterangan Transaksi",
                value=def_ket,
                placeholder="Contoh: Penjualan harian / Beli stok",
            )

        submit_tx = st.form_submit_button("💾 Simpan Transaksi", use_container_width=True)
        if submit_tx:
            if nominal_input <= 0:
                st.warning("Nominal harus lebih besar dari 0.")
            else:
                debit, kredit = mesin.tentukan_akun_otomatis(jenis_input, kategori_input)
                baris_baru = pd.DataFrame(
                    [
                        {
                            "Tanggal": tgl_input.strftime("%Y-%m-%d"),
                            "Entitas": entitas_input,
                            "Jenis": jenis_input,
                            "Kategori": kategori_input,
                            "Keterangan": ket_input if ket_input else kategori_input,
                            "Nominal": float(nominal_input),
                            "Akun_Debit": debit,
                            "Akun_Kredit": kredit,
                        }
                    ]
                )
                df_baru = pd.concat([df_tx, baris_baru], ignore_index=True)
                simpan_semua_transaksi(df_baru)
                st.session_state.df_transaksi = df_baru
                for k in ["prefill_entitas", "prefill_jenis", "prefill_nominal", "prefill_ket"]:
                    st.session_state.pop(k, None)
                st.success("✅ Transaksi berhasil disimpan ke Google Sheets!")
                st.rerun()

    st.divider()

    st.subheader("2. Edit / Revisi / Hapus Transaksi (Konfirmasi Yes / No)")
    if df_tx.empty:
        st.info("Belum ada data transaksi untuk diedit.")
    else:
        with st.expander("✏️ Buka Panel Edit / Revisi Transaksi yang Salah Simpan", expanded=True):
            opsi_baris = []
            for idx, row in df_tx.iterrows():
                label = (
