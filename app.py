import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import json
import io
import mesin

st.set_page_config(
    page_title="LAPORAN KEUANGAN LENGKAP SIRGAYO",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {display: none !important;}
    footer {display: none !important;}
    #MainMenu {visibility: hidden !important;}
    .stDeployButton {display: none !important;}
    div[data-testid="stToolbar"] {display: none !important;}
    div[data-testid="stDecoration"] {display: none !important;}
    div[data-testid="stStatusWidget"] {display: none !important;}
    .viewerBadge_container__r5tak {display: none !important;}
    .styles_viewerBadge__CvC9N {display: none !important;}
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        max-width: 100% !important;
    }
    .header-card {
        background: linear-gradient(135deg, #0F4C81 0%, #1B7A6E 100%);
        padding: 1.1rem 1rem;
        border-radius: 14px;
        color: white;
        text-align: center;
        margin-bottom: 0.9rem;
        box-shadow: 0 3px 10px rgba(0,0,0,0.12);
    }
    .header-card h2 {
        color: white !important;
        font-size: 1.25rem !important;
        font-weight: 800 !important;
        margin: 0 0 0.25rem 0 !important;
        line-height: 1.3 !important;
    }
    .header-card p {
        color: #E6F4F1 !important;
        font-size: 0.82rem !important;
        margin: 0 !important;
    }
    div.stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding-top: 0.55rem !important;
        padding-bottom: 0.55rem !important;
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
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    raw_secret = st.secrets["gcp_service_account"]
    if isinstance(raw_secret, str):
        creds_dict = json.loads(raw_secret)
    else:
        creds_dict = {k: v for k, v in raw_secret.items()}
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    return gspread.authorize(creds)


def buka_spreadsheet():
    client = get_gspread_client()
    return client.open(NAMA_SPREADSHEET)


def muat_data_transaksi() -> pd.DataFrame:
    try:
        sh = buka_spreadsheet()
        ws = sh.worksheet(TAB_TRANSAKSI)
        values = ws.get_all_values()
        if not values or len(values) <= 1:
            return pd.DataFrame(columns=mesin.KOLOM_STANDAR)
        header = values[0]
        data_rows = values[1:]
        df = pd.DataFrame(data_rows, columns=header)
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

        values = ws.get_all_values()
        if not values or len(values) <= 1:
            return DEFAULT_ENTITAS.copy(), DEFAULT_KATEGORI.copy()

        entitas = []
        kategori = []
        for row in values[1:]:
            if len(row) >= 2:
                tipe = str(row[0]).strip()
                nama = str(row[1]).strip()
                if tipe == "Entitas" and nama:
                    entitas.append(nama)
                elif tipe == "Kategori" and nama:
                    kategori.append(nama)
            elif len(row) == 1 and str(row[0]).strip():
                entitas.append(str(row[0]).strip())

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

if "halaman_aktif" not in st.session_state:
    st.session_state.halaman_aktif = "Beranda"

if "edit_idx_aktif" not in st.session_state:
    st.session_state.edit_idx_aktif = None

if "konf_hapus_idx" not in st.session_state:
    st.session_state.konf_hapus_idx = None

if "konf_simpan_edit" not in st.session_state:
    st.session_state.konf_simpan_edit = False

if "konf_rename_step" not in st.session_state:
    st.session_state.konf_rename_step = False


def refresh_semua_data():
    st.session_state.df_transaksi = muat_data_transaksi()
    ent, kat = muat_pengaturan()
    st.session_state.daftar_entitas = ent
    st.session_state.daftar_kategori = kat


df_tx = st.session_state.df_transaksi
daftar_entitas = st.session_state.daftar_entitas
daftar_kategori = st.session_state.daftar_kategori
hal = st.session_state.halaman_aktif

# ==============================================================================
# LAYAR PERTAMA (BERANDA: DERETAN TOMBOL MENU + GRAFIK DI BAWAHNYA)
# ==============================================================================
if hal == "Beranda":
    st.markdown(
        """
        <div class="header-card">
            <h2>📊 LAPORAN KEUANGAN LENGKAP SIRGAYO</h2>
            <p>Sistem Akuntansi Pribadi & Multi-Usaha (Kas Terpadu)</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("🔄 Sinkronkan Cloud", use_container_width=True):
        refresh_semua_data()
        st.toast("Data tersinkronisasi dengan Google Sheets!", icon="✅")

    daftar_menu = [
        ("Jurnal Umum", "📝 Jurnal Umum (Catat, Edit & Usaha)"),
        ("Aktiva & Hutang", "🏦 Aktiva (Aset) & Hutang"),
        ("Arus Kas", "💸 Arus Kas (Cash Flow)"),
        ("Laba Rugi", "📊 Laba Rugi (Untung / Rugi)"),
        ("Neraca", "⚖️ Neraca (Aset, Utang, Modal)"),
        ("Bagi Hasil", "🤝 Bagi Hasil Usaha"),
        ("Penggajian", "💼 Penggajian Karyawan"),
    ]

    for kode_menu, label_tombol in daftar_menu:
        if st.button(
            label_tombol,
            key=f"nav_{kode_menu}",
            use_container_width=True,
        ):
            st.session_state.halaman_aktif = kode_menu
            st.session_state.edit_idx_aktif = None
            st.session_state.konf_hapus_idx = None
            st.rerun()

    st.divider()

    # BAGIAN GRAFIK DI LAYAR PERTAMA (SAAT DIGULIR KE BAWAH)
    st.subheader("📈 Grafik Ringkasan Keuangan")
    pilihan_grafik = st.selectbox(
        "Pilih Tampilan Grafik:",
        ["Gabungan Semua Usaha & Pribadi"] + daftar_entitas,
        key="filter_grafik_beranda",
    )

    filter_arg = "Semua" if pilihan_grafik == "Gabungan Semua Usaha & Pribadi" else pilihan_grafik
    lr_g = mesin.hitung_laba_rugi(df_tx, filter_arg)
    nr_g = mesin.hitung_neraca(df_tx, filter_arg)

    g1, g2 = st.columns(2)
    g1.metric("Total Pemasukan", format_rp(lr_g["total_pendapatan"]))
    g2.metric("Total Pengeluaran", format_rp(lr_g["total_beban"]))
    g3, g4 = st.columns(2)
    g3.metric("Laba / Rugi Bersih", format_rp(lr_g["laba_bersih"]))
    g4.metric("Saldo Kas & Bank", format_rp(nr_g["kas_dan_bank"]))

    if not df_tx.empty:
        df_g = df_tx.copy()
        if filter_arg != "Semua":
            df_g = df_g[df_g["Entitas"] == filter_arg]

        if not df_g.empty:
            st.markdown("**Grafik Perbandingan Pemasukan vs Pengeluaran**")
            ringkas_jenis = (
                df_g[df_g["Jenis"].isin(["Pemasukan", "Pengeluaran"])]
                .groupby("Jenis")["Nominal"]
                .sum()
            )
            if not ringkas_jenis.empty:
                st.bar_chart(ringkas_jenis)

            st.markdown("**Grafik Rincian per Kategori**")
            ringkas_kat = df_g.groupby("Kategori")["Nominal"].sum().sort_values(ascending=False)
            if not ringkas_kat.empty:
                st.bar_chart(ringkas_kat)
        else:
            st.info(f"Belum ada data transaksi untuk {pilihan_grafik}.")
    else:
        st.info("Belum ada data transaksi untuk ditampilkan pada grafik.")

# ==============================================================================
# HALAMAN SUB-MENU (DENGAN TOMBOL KEMBALI KE MENU UTAMA DI ATAS)
# ==============================================================================
else:
    if st.button("⬅️ Kembali ke Menu Utama", type="primary", use_container_width=True):
        st.session_state.halaman_aktif = "Beranda"
        st.session_state.edit_idx_aktif = None
        st.session_state.konf_hapus_idx = None
        st.rerun()

    st.divider()

    # --------------------------------------------------------------------------
    # SUB-MENU 1: JURNAL UMUM (INPUT, KOREKSI LANGSUNG KLIK, & NAMA USAHA)
    # --------------------------------------------------------------------------
    if hal == "Jurnal Umum":
        st.subheader("📝 Input Transaksi Baru")

        with st.expander("🎙️ Ekstrak Otomatis dari Ketikan / Dikte Suara HP", expanded=False):
            teks_cepat = st.text_input(
                "Ketik atau dikte dengan mikrofon keyboard HP:",
                placeholder="Contoh: Usaha 1 jual kopi 450rb atau Pribadi beli bensin 50rb",
            )
            if st.button("⚡ Ekstrak ke Form", use_container_width=True):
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
            tgl_input = st.date_input("Tanggal", value=datetime.now())

            idx_ent = 0
            if "prefill_entitas" in st.session_state and st.session_state["prefill_entitas"] in daftar_entitas:
                idx_ent = daftar_entitas.index(st.session_state["prefill_entitas"])
            entitas_input = st.selectbox("Unit Usaha / Pribadi", daftar_entitas, index=idx_ent)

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

            def_nom = st.session_state.get("prefill_nominal", 0.0)
            nominal_input = st.number_input(
                "Nominal (Rp)", min_value=0.0, step=10000.0, value=float(def_nom)
            )

            def_ket = st.session_state.get("prefill_ket", "")
            ket_input = st.text_input(
                "Keterangan Transaksi",
                value=def_ket,
                placeholder="Contoh: Penjualan harian / Beli stok",
            )

            if st.form_submit_button("💾 Simpan Transaksi", type="primary", use_container_width=True):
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
                    st.success("✅ Transaksi berhasil disimpan!")
                    st.rerun()

        st.divider()

        # ======================================================================
        # UBAH NAMA UNIT USAHA FLEKSIBEL (LANGSUNG PILIH & KONFIRMASI YES / NO)
        # ======================================================================
        with st.expander("🏢 Ubah Nama Unit Usaha / Tambah Usaha & Kategori", expanded=False):
            st.markdown("**Ubah Nama Unit Usaha yang Sudah Ada:**")
            usaha_lama = st.selectbox("Pilih Usaha yang Mau Diganti Namanya:", daftar_entitas, key="pilih_usaha_lama")
            usaha_baru = st.text_input(
                "Ketik Nama Usaha Baru:",
                placeholder="Misal: SirGayo Coffee / Kebun Kopi",
                key="input_usaha_baru",
            )

            if st.button("🔄 Ganti Nama Usaha Ini", use_container_width=True):
                if not usaha_baru.strip():
                    st.warning("Silakan ketik nama usaha baru terlebih dahulu.")
                elif usaha_baru.strip() in daftar_entitas and usaha_baru.strip() != usaha_lama:
                    st.warning("Nama usaha baru sudah ada di daftar.")
                else:
                    st.session_state.konf_rename_step = True

            if st.session_state.konf_rename_step:
                st.warning(f"Yakin ubah **'{usaha_lama}'** menjadi **'{usaha_baru.strip()}'** beserta semua data transaksinya?")
                cy1, cy2 = st.columns(2)
                with cy1:
                    if st.button("✅ YES, Ubah Nama", type="primary", use_container_width=True):
                        nama_baru_clean = usaha_baru.strip()
                        entitas_updated = [
                            nama_baru_clean if e == usaha_lama else e for e in daftar_entitas
                        ]
                        simpan_pengaturan(entitas_updated, daftar_kategori)
                        st.session_state.daftar_entitas = entitas_updated

                        if not df_tx.empty:
                            df_rename = df_tx.copy()
                            df_rename["Entitas"] = df_rename["Entitas"].replace(usaha_lama, nama_baru_clean)
                            simpan_semua_transaksi(df_rename)
                            st.session_state.df_transaksi = df_rename

                        st.session_state.konf_rename_step = False
                        st.success(f"✅ Berhasil diubah menjadi '{nama_baru_clean}'!")
                        st.rerun()
                with cy2:
                    if st.button("❌ NO, Batal", use_container_width=True):
                        st.session_state.konf_rename_step = False
                        st.rerun()

            st.divider()
            tambah_ent_baru = st.text_input("Tambah Unit Usaha Baru:", key="add_ent_baru")
            if st.button("➕ Simpan Unit Usaha Baru", use_container_width=True):
                if tambah_ent_baru.strip() and tambah_ent_baru.strip() not in daftar_entitas:
                    ent_new = daftar_entitas + [tambah_ent_baru.strip()]
                    simpan_pengaturan(ent_new, daftar_kategori)
                    st.session_state.daftar_entitas = ent_new
                    st.success(f"Unit usaha '{tambah_ent_baru.strip()}' ditambahkan!")
                    st.rerun()

            tambah_kat_baru = st.text_input("Tambah Kategori Baru:", key="add_kat_baru")
            if st.button("➕ Simpan Kategori Baru", use_container_width=True):
                if tambah_kat_baru.strip() and tambah_kat_baru.strip() not in daftar_kategori:
                    kat_new = daftar_kategori + [tambah_kat_baru.strip()]
                    simpan_pengaturan(daftar_entitas, kat_new)
                    st.session_state.daftar_kategori = kat_new
                    st.success(f"Kategori '{tambah_kat_baru.strip()}' ditambahkan!")
                    st.rerun()

        # ======================================================================
        # DAFTAR TRANSAKSI DENGAN TOMBOL KOREKSI LANGSUNG DI SETIAP ITEM
        # ======================================================================
        st.subheader("📒 Riwayat Jurnal (Ketuk Koreksi pada Transaksi)")
        if df_tx.empty:
            st.info("Belum ada catatan jurnal.")
        else:
            for idx in range(len(df_tx) - 1, -1, -1):
                row = df_tx.loc[idx]
                with st.container(border=True):
                    baris_info = f"**{row['Tanggal']} • {row['Entitas']}** ({row['Jenis']})"
                    baris_ket = f"{row['Kategori']} — _{row['Keterangan']}_"
                    baris_nom = f"### {format_rp(row['Nominal'])}"
                    st.markdown(baris_info + "\n\n" + baris_ket + "\n\n" + baris_nom)

                    b_edit, b_del = st.columns(2)
                    with b_edit:
                        if st.button("✏️ Koreksi", key=f"btn_edit_{idx}", use_container_width=True):
                            if st.session_state.edit_idx_aktif == idx:
                                st.session_state.edit_idx_aktif = None
                            else:
                                st.session_state.edit_idx_aktif = idx
                                st.session_state.konf_simpan_edit = False
                                st.session_state.konf_hapus_idx = None
                            st.rerun()
                    with b_del:
                        if st.button("🗑️ Hapus", key=f"btn_del_{idx}", use_container_width=True):
                            st.session_state.konf_hapus_idx = idx
                            st.session_state.edit_idx_aktif = None
                            st.rerun()

                    # Konfirmasi Hapus Yes / No langsung di kartu transaksi
                    if st.session_state.konf_hapus_idx == idx:
                        st.warning("⚠️ Yakin hapus transaksi ini?")
                        hy, hn = st.columns(2)
                        with hy:
                            if st.button("✅ YES, Hapus", key=f"yes_del_{idx}", type="primary", use_container_width=True):
                                df_revisi = df_tx.drop(index=idx).reset_index(drop=True)
                                simpan_semua_transaksi(df_revisi)
                                st.session_state.df_transaksi = df_revisi
                                st.session_state.konf_hapus_idx = None
                                st.success("🗑️ Transaksi dihapus!")
                                st.rerun()
                        with hn:
                            if st.button("❌ NO, Batal", key=f"no_del_{idx}", use_container_width=True):
                                st.session_state.konf_hapus_idx = None
                                st.rerun()

                    # Panel Koreksi langsung terbuka tepat di bawah transaksi yang diklik
                    if st.session_state.edit_idx_aktif == idx:
                        st.markdown("---")
                        st.markdown("**🔧 Ubah Data Transaksi Ini:**")
                        try:
                            tgl_lama_dt = datetime.strptime(str(row["Tanggal"]), "%Y-%m-%d")
                        except Exception:
                            tgl_lama_dt = datetime.now()

                        new_tgl = st.date_input("Tanggal", value=tgl_lama_dt, key=f"ed_tgl_{idx}")

                        list_ent_e = daftar_entitas.copy()
                        if row["Entitas"] not in list_ent_e:
                            list_ent_e.append(row["Entitas"])
                        new_ent = st.selectbox(
                            "Pindah Usaha / Pribadi",
                            options=list_ent_e,
                            index=list_ent_e.index(row["Entitas"]),
                            key=f"ed_ent_{idx}",
                        )

                        opsi_j_e = [
                            "Pemasukan",
                            "Pengeluaran",
                            "Tambah Aktiva",
                            "Tambah Hutang",
                            "Bayar Hutang",
                            "Tambah Modal",
                        ]
                        if row["Jenis"] not in opsi_j_e:
                            opsi_j_e.append(row["Jenis"])
                        new_jns = st.selectbox(
                            "Jenis Transaksi",
                            options=opsi_j_e,
                            index=opsi_j_e.index(row["Jenis"]),
                            key=f"ed_jns_{idx}",
                        )

                        list_kat_e = daftar_kategori.copy()
                        if row["Kategori"] not in list_kat_e:
                            list_kat_e.append(row["Kategori"])
                        new_kat = st.selectbox(
                            "Kategori",
                            options=list_kat_e,
                            index=list_kat_e.index(row["Kategori"]),
                            key=f"ed_kat_{idx}",
                        )

                        new_nom = st.number_input(
                            "Nominal (Rp)",
                            min_value=0.0,
                            step=10000.0,
                            value=float(row["Nominal"]),
                            key=f"ed_nom_{idx}",
                        )

                        new_ket = st.text_input(
                            "Keterangan",
                            value=str(row["Keterangan"]),
                            key=f"ed_ket_{idx}",
                        )

                        if not st.session_state.konf_simpan_edit:
                            if st.button("💾 Simpan Perubahan", key=f"ask_save_{idx}", type="primary", use_container_width=True):
                                st.session_state.konf_simpan_edit = True
                                st.rerun()
                        else:
                            st.warning("⚠️ Konfirmasi: Simpan perubahan transaksi ini?")
                            sy, sn = st.columns(2)
                            with sy:
                                if st.button("✅ YES, Simpan", key=f"yes_save_{idx}", type="primary", use_container_width=True):
                                    df_revisi = df_tx.copy()
                                    d_baru, k_baru = mesin.tentukan_akun_otomatis(new_jns, new_kat)
                                    df_revisi.loc[idx, "Tanggal"] = new_tgl.strftime("%Y-%m-%d")
                                    df_revisi.loc[idx, "Entitas"] = new_ent
                                    df_revisi.loc[idx, "Jenis"] = new_jns
                                    df_revisi.loc[idx, "Kategori"] = new_kat
                                    df_revisi.loc[idx, "Keterangan"] = new_ket
                                    df_revisi.loc[idx, "Nominal"] = float(new_nom)
                                    df_revisi.loc[idx, "Akun_Debit"] = d_baru
                                    df_revisi.loc[idx, "Akun_Kredit"] = k_baru

                                    simpan_semua_transaksi(df_revisi)
                                    st.session_state.df_transaksi = df_revisi
                                    st.session_state.edit_idx_aktif = None
                                    st.session_state.konf_simpan_edit = False
                                    st.success("✅ Data berhasil dikoreksi!")
                                    st.rerun()
                            with sn:
                                if st.button("❌ NO, Batal", key=f"no_save_{idx}", use_container_width=True):
                                    st.session_state.konf_simpan_edit = False
                                    st.session_state.edit_idx_aktif = None
                                    st.rerun()

    # --------------------------------------------------------------------------
    # SUB-MENU 2: PENAMBAHAN AKTIVA (ASET) & HUTANG
    # --------------------------------------------------------------------------
    elif hal == "Aktiva & Hutang":
        st.subheader("🏦 Tambah Aktiva (Aset) & Hutang")
        st.info("Semua pencatatan di sini otomatis masuk ke Laporan Neraca.")

        st.markdown("### ➕ Tambah Aktiva (Aset) / Saldo Kas Awal")
        with st.form("form_aktiva", clear_on_submit=True):
            tgl_akt = st.date_input("Tanggal Pencatatan", value=datetime.now(), key="tgl_akt")
            ent_akt = st.selectbox("Milik Entitas / Usaha", daftar_entitas, key="ent_akt")
            tipe_akt = st.selectbox(
                "Jenis Penambahan Aktiva",
                [
                    "Tambah Aktiva Tetap (Peralatan / Mesin / Kendaraan)",
                    "Tambah Saldo Kas Awal / Setoran Modal Tunai",
                ],
            )
            nama_aset = st.text_input(
                "Nama Aset / Pos Aktiva",
                placeholder="Contoh: Mesin Espresso / Saldo Kas Awal / Motor",
            )
            nilai_aset = st.number_input(
                "Nilai Aktiva (Rp)", min_value=0.0, step=50000.0, key="val_akt"
            )
            ket_aset = st.text_input(
                "Keterangan",
                placeholder="Contoh: Pembelian tunai / Saldo awal pembukuan",
                key="ket_akt",
            )

            if st.form_submit_button("💾 Simpan Aktiva ke Neraca", type="primary", use_container_width=True):
                if nilai_aset <= 0:
                    st.warning("Nilai aktiva harus lebih dari 0.")
                else:
                    if "Saldo Kas Awal" in tipe_akt:
                        jenis_fix = "Tambah Modal"
                        kat_fix = nama_aset.strip() if nama_aset.strip() else "Modal Pemilik"
                    else:
                        jenis_fix = "Tambah Aktiva"
                        kat_fix = nama_aset.strip() if nama_aset.strip() else "Peralatan & Mesin"

                    debit, kredit = mesin.tentukan_akun_otomatis(jenis_fix, kat_fix)
                    baris_akt = pd.DataFrame(
                        [
                            {
                                "Tanggal": tgl_akt.strftime("%Y-%m-%d"),
                                "Entitas": ent_akt,
                                "Jenis": jenis_fix,
                                "Kategori": kat_fix,
                                "Keterangan": ket_aset if ket_aset else f"Penambahan {kat_fix}",
                                "Nominal": float(nilai_aset),
                                "Akun_Debit": debit,
                                "Akun_Kredit": kredit,
                            }
                        ]
                    )
                    df_baru = pd.concat([df_tx, baris_akt], ignore_index=True)
                    simpan_semua_transaksi(df_baru)
                    st.session_state.df_transaksi = df_baru
                    st.success(f"✅ Aktiva '{kat_fix}' ({format_rp(nilai_aset)}) tersimpan!")
                    st.rerun()

        st.divider()
        st.markdown("### 💳 Catat Hutang Baru / Bayar Cicilan")
        with st.form("form_hutang", clear_on_submit=True):
            tgl_htg = st.date_input("Tanggal Transaksi Hutang", value=datetime.now(), key="tgl_htg")
            ent_htg = st.selectbox("Tanggungan Entitas / Usaha", daftar_entitas, key="ent_htg")
            aksi_htg = st.selectbox(
                "Jenis Transaksi Hutang",
                [
                    "Tambah Hutang (Pinjaman Masuk / Hutang Baru)",
                    "Bayar Hutang (Cicilan / Pelunasan Hutang)",
                ],
            )
            nama_kreditur = st.text_input(
                "Nama Kreditur / Jenis Hutang",
                placeholder="Contoh: Pinjaman Bank BRI / Hutang Supplier",
            )
            nilai_htg = st.number_input(
                "Nominal Hutang / Cicilan (Rp)", min_value=0.0, step=50000.0, key="val_htg"
            )
            ket_htg = st.text_input(
                "Keterangan",
                placeholder="Contoh: Pinjaman modal / Cicilan ke-1",
                key="ket_htg",
            )

            if st.form_submit_button("💾 Simpan Catatan Hutang", type="primary", use_container_width=True):
                if nilai_htg <= 0:
                    st.warning("Nominal hutang harus lebih dari 0.")
                else:
                    jenis_h = "Tambah Hutang" if "Tambah Hutang" in aksi_htg else "Bayar Hutang"
                    kat_h = nama_kreditur.strip() if nama_kreditur.strip() else "Hutang Usaha"
                    debit, kredit = mesin.tentukan_akun_otomatis(jenis_h, kat_h)

                    baris_htg = pd.DataFrame(
                        [
                            {
                                "Tanggal": tgl_htg.strftime("%Y-%m-%d"),
                                "Entitas": ent_htg,
                                "Jenis": jenis_h,
                                "Kategori": kat_h,
                                "Keterangan": ket_htg if ket_htg else f"{jenis_h} - {kat_h}",
                                "Nominal": float(nilai_htg),
                                "Akun_Debit": debit,
                                "Akun_Kredit": kredit,
                            }
                        ]
                    )
                    df_baru = pd.concat([df_tx, baris_htg], ignore_index=True)
                    simpan_semua_transaksi(df_baru)
                    st.session_state.df_transaksi = df_baru
                    st.success(f"✅ {jenis_h} ({kat_h}) sebesar {format_rp(nilai_htg)} tersimpan!")
                    st.rerun()

    # --------------------------------------------------------------------------
    # SUB-MENU 3: ARUS KAS (CASH FLOW) - MURNI PENYAJIAN LAPORAN
    # --------------------------------------------------------------------------
    elif hal == "Arus Kas":
        st.subheader("💸 Laporan Arus Kas (Cash Flow)")
        filter_ent = st.selectbox("Pilih Entitas / Unit Usaha:", ["Semua"] + daftar_entitas)
        ak = mesin.hitung_arus_kas(df_tx, filter_ent)

        st.metric("Saldo Kas & Bank Akhir", format_rp(ak["saldo_kas_akhir"]))
        df_arus_tampil = pd.DataFrame(
            [
                {"Aktivitas Arus Kas": "Arus Kas Operasional", "Jumlah": format_rp(ak["arus_operasional"])},
                {"Aktivitas Arus Kas": "Arus Kas Investasi (Beli Aset)", "Jumlah": format_rp(ak["arus_investasi"])},
                {"Aktivitas Arus Kas": "Arus Kas Pendanaan (Modal & Hutang)", "Jumlah": format_rp(ak["arus_pendanaan"])},
                {"Aktivitas Arus Kas": "SALDO KAS & BANK AKHIR", "Jumlah": format_rp(ak["saldo_kas_akhir"])},
            ]
        )
        st.dataframe(df_arus_tampil, use_container_width=True, hide_index=True)

    # --------------------------------------------------------------------------
    # SUB-MENU 4: LABA RUGI (UNTUNG / RUGI) - MURNI PENYAJIAN LAPORAN
    # --------------------------------------------------------------------------
    elif hal == "Laba Rugi":
        st.subheader("📊 Laporan Laba Rugi (Untung / Rugi)")
        filter_ent = st.selectbox("Pilih Entitas / Unit Usaha:", ["Semua"] + daftar_entitas)
        lr = mesin.hitung_laba_rugi(df_tx, filter_ent)

        st.metric("Total Pendapatan", format_rp(lr["total_pendapatan"]))
        st.metric("Total Pengeluaran", format_rp(lr["total_beban"]))
        st.metric("Laba / Rugi Bersih", format_rp(lr["laba_bersih"]))

        st.markdown("**Rincian Pemasukan**")
        if not lr["rincian_masuk"].empty:
            df_m = lr["rincian_masuk"].copy()
            df_m["Nominal"] = df_m["Nominal"].apply(format_rp)
            st.dataframe(df_m, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada data pemasukan.")

        st.markdown("**Rincian Pengeluaran**")
        if not lr["rincian_keluar"].empty:
            df_k = lr["rincian_keluar"].copy()
            df_k["Nominal"] = df_k["Nominal"].apply(format_rp)
            st.dataframe(df_k, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada data pengeluaran.")

    # --------------------------------------------------------------------------
    # SUB-MENU 5: NERACA (ASET, UTANG, MODAL) - MURNI PENYAJIAN LAPORAN
    # --------------------------------------------------------------------------
    elif hal == "Neraca":
        st.subheader("⚖️ Laporan Neraca (Aset, Utang, Modal)")
        filter_ent = st.selectbox("Pilih Entitas / Unit Usaha:", ["Semua"] + daftar_entitas)
        nr = mesin.hitung_neraca(df_tx, filter_ent)

        st.markdown("#### AKTIVA (ASET)")
        data_aktiva = [
            {"Pos Aktiva": "Kas & Saldo Bank", "Nilai": format_rp(nr["kas_dan_bank"])},
        ]
        for _, r in nr["rincian_aktiva"].iterrows():
            data_aktiva.append(
                {"Pos Aktiva": f"Aset Tetap: {r['Kategori']}", "Nilai": format_rp(r["Nominal"])}
            )
        data_aktiva.append(
            {"Pos Aktiva": "TOTAL AKTIVA", "Nilai": format_rp(nr["total_aktiva"])}
        )
        st.dataframe(pd.DataFrame(data_aktiva), use_container_width=True, hide_index=True)

        st.markdown("#### PASIVA (UTANG & MODAL)")
        data_pasiva = []
        for _, r in nr["rincian_hutang"].iterrows():
            data_pasiva.append(
                {"Pos Pasiva": f"Hutang: {r['Kategori']}", "Nilai": format_rp(r["Nominal"])}
            )
        if nr["rincian_hutang"].empty:
            data_pasiva.append({"Pos Pasiva": "Total Kewajiban / Hutang", "Nilai": format_rp(0)})
        data_pasiva.append({"Pos Pasiva": "Modal Disetor / Awal", "Nilai": format_rp(nr["modal_disetor"])})
        data_pasiva.append({"Pos Pasiva": "Laba / Rugi Berjalan", "Nilai": format_rp(nr["laba_berjalan"])})
        data_pasiva.append({"Pos Pasiva": "TOTAL PASIVA", "Nilai": format_rp(nr["total_pasiva"])})
        st.dataframe(pd.DataFrame(data_pasiva), use_container_width=True, hide_index=True)

        if not df_tx.empty:
            ak = mesin.hitung_arus_kas(df_tx, filter_ent)
            df_arus_xl = pd.DataFrame(
                [
                    {"Aktivitas": "Operasional", "Jumlah": ak["arus_operasional"]},
                    {"Aktivitas": "Investasi", "Jumlah": ak["arus_investasi"]},
                    {"Aktivitas": "Pendanaan", "Jumlah": ak["arus_pendanaan"]},
                    {"Aktivitas": "Saldo Kas Akhir", "Jumlah": ak["saldo_kas_akhir"]},
                ]
            )
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                df_tx.to_excel(writer, sheet_name="Jurnal_Umum", index=False)
                df_arus_xl.to_excel(writer, sheet_name="Arus_Kas", index=False)
                pd.DataFrame(data_aktiva).to_excel(writer, sheet_name="Neraca_Aktiva", index=False)
                pd.DataFrame(data_pasiva).to_excel(writer, sheet_name="Neraca_Pasiva", index=False)
            st.download_button(
                label="📥 Unduh Laporan Keuangan Lengkap (.xlsx)",
                data=buffer.getvalue(),
                file_name=f"Laporan_Keuangan_SirGayo_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    # --------------------------------------------------------------------------
    # SUB-MENU 6: BAGI HASIL USAHA
    # --------------------------------------------------------------------------
    elif hal == "Bagi Hasil":
        st.subheader("🤝 Perhitungan & Pencatatan Bagi Hasil")
        entitas_usaha_saja = [e for e in daftar_entitas if e.lower() != "pribadi"]
        if not entitas_usaha_saja:
            entitas_usaha_saja = daftar_entitas

        bh_entitas = st.selectbox("Pilih Unit Usaha:", entitas_usaha_saja, key="bh_ent")
        lr_unit = mesin.hitung_laba_rugi(df_tx, bh_entitas)
        laba_unit = lr_unit["laba_bersih"]

        st.metric(f"Laba Bersih Tersedia ({bh_entitas})", format_rp(laba_unit))

        porsi_pemilik = st.slider("Porsi Pemilik / SirGayo (%)", 0, 100, 60)
        porsi_mitra = 100 - porsi_pemilik

        nominal_pemilik = max(0.0, laba_unit * (porsi_pemilik / 100.0))
        nominal_mitra = max(0.0, laba_unit * (porsi_mitra / 100.0))

        st.info(f"**Bagian Pemilik ({porsi_pemilik}%):** {format_rp(nominal_pemilik)}")
        st.info(f"**Bagian Mitra ({porsi_mitra}%):** {format_rp(nominal_mitra)}")

        nama_mitra = st.text_input("Nama Mitra / Pengelola:", placeholder="Contoh: Mitra Operasional")
        if st.button("💾 Catat Transaksi Bagi Hasil", type="primary", use_container_width=True):
            if laba_unit <= 0:
                st.warning("Laba bersih unit usaha harus positif untuk membagikan hasil.")
            else:
                tgl_skg = datetime.now().strftime("%Y-%m-%d")
                baris_bh = []
                if nominal_mitra > 0:
                    d1, k1 = mesin.tentukan_akun_otomatis("Pengeluaran", "Bagi Hasil")
                    baris_bh.append(
                        {
                            "Tanggal": tgl_skg,
                            "Entitas": bh_entitas,
                            "Jenis": "Pengeluaran",
                            "Kategori": "Bagi Hasil",
                            "Keterangan": f"Bagi hasil mitra ({porsi_mitra}%) - {nama_mitra}",
                            "Nominal": float(nominal_mitra),
                            "Akun_Debit": d1,
                            "Akun_Kredit": k1,
                        }
                    )
                if nominal_pemilik > 0:
                    d2, k2 = mesin.tentukan_akun_otomatis("Pengeluaran", "Bagi Hasil")
                    baris_bh.append(
                        {
                            "Tanggal": tgl_skg,
                            "Entitas": bh_entitas,
                            "Jenis": "Pengeluaran",
                            "Kategori": "Bagi Hasil",
                            "Keterangan": f"Distribusi laba ke Pemilik ({porsi_pemilik}%)",
                            "Nominal": float(nominal_pemilik),
                            "Akun_Debit": d2,
                            "Akun_Kredit": k2,
                        }
                    )
                    if "Pribadi" in daftar_entitas:
                        d3, k3 = mesin.tentukan_akun_otomatis("Pemasukan", "Bagi Hasil")
                        baris_bh.append(
                            {
                                "Tanggal": tgl_skg,
                                "Entitas": "Pribadi",
                                "Jenis": "Pemasukan",
                                "Kategori": "Bagi Hasil",
                                "Keterangan": f"Terima bagi hasil dari {bh_entitas} ({porsi_pemilik}%)",
                                "Nominal": float(nominal_pemilik),
                                "Akun_Debit": d3,
                                "Akun_Kredit": k3,
                            }
                        )

                df_baru = pd.concat([df_tx, pd.DataFrame(baris_bh)], ignore_index=True)
                simpan_semua_transaksi(df_baru)
                st.session_state.df_transaksi = df_baru
                st.success("✅ Transaksi bagi hasil berhasil dicatat!")
                st.rerun()

    # --------------------------------------------------------------------------
    # SUB-MENU 7: PENGGAJIAN KARYAWAN
    # --------------------------------------------------------------------------
    elif hal == "Penggajian":
        st.subheader("💼 Penggajian Karyawan")
        with st.form("form_gaji", clear_on_submit=True):
            tgl_gaji = st.date_input("Tanggal Pembayaran Gaji", value=datetime.now(), key="tgl_gj")
            ent_gaji = st.selectbox("Beban Unit Usaha:", daftar_entitas, key="ent_gj")
            nama_karyawan = st.text_input("Nama Karyawan:", placeholder="Contoh: Ahmad")
            gaji_pokok = st.number_input("Gaji Pokok (Rp)", min_value=0.0, step=50000.0)
            bonus_gaji = st.number_input("Bonus / Lembur (Rp)", min_value=0.0, step=25000.0)
            potongan_kasbon = st.number_input("Potongan Kasbon / Lainnya (Rp)", min_value=0.0, step=25000.0)

            total_gaji_bersih = max(0.0, gaji_pokok + bonus_gaji - potongan_kasbon)
            st.info(f"**Total Gaji Dibayarkan:** {format_rp(total_gaji_bersih)}")

            if st.form_submit_button("💾 Simpan Pembayaran Gaji", type="primary", use_container_width=True):
                if total_gaji_bersih <= 0 or not nama_karyawan.strip():
                    st.warning("Pastikan nama karyawan diisi dan total gaji lebih dari 0.")
                else:
                    d_gj, k_gj = mesin.tentukan_akun_otomatis("Pengeluaran", "Gaji Karyawan")
                    baris_gj = pd.DataFrame(
                        [
                            {
                                "Tanggal": tgl_gaji.strftime("%Y-%m-%d"),
                                "Entitas": ent_gaji,
                                "Jenis": "Pengeluaran",
                                "Kategori": "Gaji Karyawan",
                                "Keterangan": (
                                    f"Gaji {nama_karyawan.strip()} "
                                    f"(Pokok: {format_rp(gaji_pokok)}, Bonus: {format_rp(bonus_gaji)}, Pot: {format_rp(potongan_kasbon)})"
                                ),
                                "Nominal": float(total_gaji_bersih),
                                "Akun_Debit": d_gj,
                                "Akun_Kredit": k_gj,
                            }
                        ]
                    )
                    df_baru = pd.concat([df_tx, baris_gj], ignore_index=True)
                    simpan_semua_transaksi(df_baru)
                    st.session_state.df_transaksi = df_baru
                    st.success(f"✅ Gaji {nama_karyawan.strip()} ({format_rp(total_gaji_bersih)}) tersimpan!")
                    st.rerun()
