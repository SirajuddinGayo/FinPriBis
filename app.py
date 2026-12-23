import streamlit as st
import pandas as pd
import datetime
import uuid
import json
import gspread
from google.oauth2.service_account import Credentials
import mesin

st.set_page_config(
    page_title="Laporan Keuangan Lengkap SirGayo",
    page_icon="📊",
    layout="centered"
)

# --- CSS TAMPILAN MOBILE & BANNER ---
st.markdown("""
<style>
    .banner-box {
        background: linear-gradient(135deg, #0d47a1 0%, #1b5e20 100%);
        padding: 20px;
        border-radius: 14px;
        color: white;
        text-align: center;
        margin-bottom: 18px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.15);
    }
    .banner-title {
        font-size: 20px;
        font-weight: 800;
        margin: 0;
        letter-spacing: 0.5px;
    }
    .banner-sub {
        font-size: 13px;
        opacity: 0.9;
        margin-top: 4px;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 10px;
        font-weight: 600;
        padding: 10px 14px;
    }
    .tx-card {
        background-color: #f8f9fa;
        border-left: 5px solid #0d47a1;
        padding: 12px;
        border-radius: 8px;
        margin-bottom: 8px;
        color: #111;
    }
    .tx-card-out {
        border-left-color: #c62828;
    }
    .tx-card-in {
        border-left-color: #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# --- KONEKSI GOOGLE SHEETS ---
@st.cache_resource
def init_gsheets():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    raw_secret = st.secrets["gcp_service_account"]
    if isinstance(raw_secret, str):
        creds_dict = json.loads(raw_secret)
    else:
        creds_dict = dict(raw_secret)

    if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
        creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")

    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    client = gspread.authorize(creds)
    sh = client.open("KasTerpadu_DB")
    return sh

def muat_semua_data():
    sh = init_gsheets()
    ws_tx = sh.sheet1
    records = ws_tx.get_all_records()
    if not records:
        headers = ["ID", "Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]
        ws_tx.clear()
        ws_tx.append_row(headers)
        df_tx = pd.DataFrame(columns=headers)
    else:
        df_tx = mesin.bersihkan_dataframe(pd.DataFrame(records))

    try:
        ws_set = sh.worksheet("Pengaturan")
    except gspread.WorksheetNotFound:
        ws_set = sh.add_worksheet(title="Pengaturan", rows=100, cols=5)
        ws_set.append_row(["Tipe", "Nilai"])
        for e in mesin.ENTITAS_DEFAULT:
            ws_set.append_row(["Entitas", e])
        for k in mesin.KATEGORI_DEFAULT:
            ws_set.append_row(["Kategori", k])

    set_records = ws_set.get_all_records()
    entitas_list = [r["Nilai"] for r in set_records if r.get("Tipe") == "Entitas" and r.get("Nilai")]
    kategori_list = [r["Nilai"] for r in set_records if r.get("Tipe") == "Kategori" and r.get("Nilai")]

    for k_def in mesin.KATEGORI_DEFAULT:
        if k_def not in kategori_list:
            kategori_list.append(k_def)
            ws_set.append_row(["Kategori", k_def])

    if not entitas_list:
        entitas_list = mesin.ENTITAS_DEFAULT.copy()

    return df_tx, entitas_list, kategori_list

def simpan_dataframe_ke_sheet(df):
    sh = init_gsheets()
    ws_tx = sh.sheet1
    df_clean = mesin.bersihkan_dataframe(df)
    ws_tx.clear()
    rows = [df_clean.columns.tolist()] + df_clean.values.tolist()
    ws_tx.update(rows)

def simpan_pengaturan_ke_sheet(entitas_list, kategori_list):
    sh = init_gsheets()
    ws_set = sh.worksheet("Pengaturan")
    ws_set.clear()
    rows = [["Tipe", "Nilai"]]
    for e in entitas_list:
        rows.append(["Entitas", e])
    for k in kategori_list:
        rows.append(["Kategori", k])
    ws_set.update(rows)

def format_rp(angka):
    return f"Rp {angka:,.0f}".replace(",", ".")

# --- INISIALISASI SESSION STATE ---
if "menu" not in st.session_state:
    st.session_state.menu = "Beranda"
if "confirm_hapus_id" not in st.session_state:
    st.session_state.confirm_hapus_id = None
if "edit_tx_id" not in st.session_state:
    st.session_state.edit_tx_id = None
if "confirm_rename_entitas" not in st.session_state:
    st.session_state.confirm_rename_entitas = False

try:
    df_transaksi, daftar_entitas, daftar_kategori = muat_semua_data()
except Exception as e:
    st.error(f"Gagal terhubung ke Google Sheets KasTerpadu_DB: {e}")
    st.stop()

# --- HEADER BANNER ---
st.markdown("""
<div class="banner-box">
    <p class="banner-title">LAPORAN KEUANGAN LENGKAP SIRGAYO</p>
    <p class="banner-sub">Sistem Akuntansi Terpadu Pribadi & Multi-Unit Usaha (Standar SAK)</p>
</div>
""", unsafe_allow_html=True)

def tombol_kembali():
    if st.button("⬅️ Kembali ke Menu Utama", key=f"back_{st.session_state.menu}"):
        st.session_state.menu = "Beranda"
        st.session_state.confirm_hapus_id = None
        st.session_state.edit_tx_id = None
        st.rerun()

# ==========================================
# 1. LAYAR BERANDA
# ==========================================
if st.session_state.menu == "Beranda":
    st.subheader("📌 Menu Utama")
    if st.button("📝 Jurnal Umum & Kelola Entitas", key="nav_jurnal"):
        st.session_state.menu = "Jurnal"
        st.rerun()
    if st.button("💸 Laporan Arus Kas", key="nav_aruskas"):
        st.session_state.menu = "ArusKas"
        st.rerun()
    if st.button("📈 Laporan Laba Rugi", key="nav_labarugi"):
        st.session_state.menu = "LabaRugi"
        st.rerun()
    if st.button("⚖️ Neraca (Laporan Posisi Keuangan)", key="nav_neraca"):
        st.session_state.menu = "Neraca"
        st.rerun()
    if st.button("🤝 Modul Bagi Hasil Usaha", key="nav_bagihasil"):
        st.session_state.menu = "BagiHasil"
        st.rerun()
    if st.button("👥 Modul Penggajian", key="nav_penggajian"):
        st.session_state.menu = "Penggajian"
        st.rerun()

    st.divider()
    st.subheader("📊 Grafik Ringkasan Keuangan")
    pilihan_grafik = st.selectbox(
        "Tampilkan Data:",
        ["Gabungan (Semua Entitas)"] + daftar_entitas,
        key="grafik_entitas"
    )

    lr_all = mesin.hitung_laba_rugi(df_transaksi, pilihan_grafik)
    neraca_all = mesin.hitung_neraca(df_transaksi, pilihan_grafik)

    c1, c2 = st.columns(2)
    c1.metric("Total Pendapatan", format_rp(lr_all["total_pendapatan"]))
    c2.metric("Total Beban", format_rp(lr_all["total_beban"]))
    c3, c4 = st.columns(2)
    c3.metric("Laba Bersih", format_rp(lr_all["laba_bersih"]))
    c4.metric("Total Aset (Neraca)", format_rp(neraca_all["total_aset"]))

    chart_df = pd.DataFrame({
        "Pos Keuangan": ["Pendapatan", "Beban", "Laba Bersih", "Kas", "Aset Tetap", "Hutang"],
        "Nominal": [
            lr_all["total_pendapatan"],
            lr_all["total_beban"],
            lr_all["laba_bersih"],
            neraca_all["kas_setara_kas"],
            neraca_all["aset_tetap"],
            neraca_all["total_hutang"]
        ]
    }).set_index("Pos Keuangan")
    st.bar_chart(chart_df)

# ==========================================
# 2. JURNAL UMUM
# ==========================================
elif st.session_state.menu == "Jurnal":
    tombol_kembali()
    st.header("📝 Jurnal Umum")

    tab_input, tab_riwayat, tab_entitas = st.tabs([
        "➕ Input Jurnal (Cepat / Suara / Excel)", "📜 Riwayat & Revisi", "🏢 Nama Usaha & Kategori"
    ])

    with tab_input:
        mode_input = st.radio(
            "Pilih Cara Input:",
            ["🎙️ Input Pintar (Ketik / Dikte Suara HP)", "📋 Input Manual Lengkap", "📥 Impor dari File Excel / CSV"],
            horizontal=False,
            key="mode_input_jurnal"
        )

        if mode_input == "🎙️ Input Pintar (Ketik / Dikte Suara HP)":
            st.info("💡 Ketuk kolom teks di bawah lalu tekan ikon **Mikrofon (Suara)** di keyboard HP Anda. Contoh: *'Beli gula 5 bungkus 75 rb'* atau *'Penjualan kopi 20 cup 300 ribu'*.")
            tgl_p = st.date_input("Tanggal Transaksi", value=datetime.date.today(), min_value=datetime.date(2000, 1, 1), key="tgl_pintar")
            ent_p = st.selectbox("Unit Usaha / Entitas", daftar_entitas, key="ent_pintar")
            kat_p = st.selectbox("Kategori Akun", daftar_kategori, key="kat_pintar")
            teks_pintar = st.text_input("Ketik atau Ucapkan Transaksi:", placeholder="Contoh: Beli susu 4 kaleng 60 rb", key="teks_pintar_box")

            hasil_p = mesin.parse_input_pintar(teks_pintar)

            if teks_pintar.strip():
                st.markdown("**🔍 Hasil Deteksi Otomatis:**")
                col_p1, col_p2, col_p3 = st.columns(3)
                col_p1.metric("Jenis", hasil_p["jenis"])
                info_sat = f"{hasil_p['qty']} {hasil_p['satuan']}" if hasil_p["satuan"] else "-"
                col_p2.metric("Jumlah / Satuan", info_sat)
                col_p3.metric("Nilai Rupiah", format_rp(hasil_p["nominal"]))

            jenis_final = st.radio("Konfirmasi Jenis Arus:", ["Pemasukan", "Pengeluaran"], index=0 if hasil_p["jenis"] == "Pemasukan" else 1, horizontal=True, key="jen_pintar_konf")
            nominal_final = st.number_input("Konfirmasi Nominal (Rp):", value=float(hasil_p["nominal"]), min_value=0.0, step=5000.0, format="%.0f", key="nom_pintar_konf")

            if st.button("💾 Simpan Transaksi Pintar ke Jurnal", key="btn_simpan_pintar"):
                if nominal_final <= 0 or not teks_pintar.strip():
                    st.warning("Ucapkan/ketik transaksi dan pastikan nominal terdeteksi lebih dari 0.")
                else:
                    baru = pd.DataFrame([{
                        "ID": str(uuid.uuid4())[:8],
                        "Tanggal": str(tgl_p),
                        "Entitas": ent_p,
                        "Jenis": jenis_final,
                        "Kategori": kat_p,
                        "Keterangan": hasil_p["keterangan"],
                        "Nominal": float(nominal_final)
                    }])
                    df_gabung = pd.concat([df_transaksi, baru], ignore_index=True)
                    simpan_dataframe_ke_sheet(df_gabung)
                    st.success("✅ Transaksi berhasil disimpan!")
                    st.rerun()

        elif mode_input == "📋 Input Manual Lengkap":
            st.info("💡 Untuk mencatat aset lama seperti pembelian tapak rumah tahun 2021, pilih Tanggal 2021, Jenis **Pengeluaran**, dan Kategori **Aset Tetap / Properti**.")
            with st.form("form_jurnal_manual", clear_on_submit=True):
                tgl = st.date_input("Tanggal Transaksi", value=datetime.date.today(), min_value=datetime.date(2000, 1, 1))
                entitas = st.selectbox("Unit Usaha / Entitas", daftar_entitas)
                jenis = st.radio("Jenis Arus", ["Pemasukan", "Pengeluaran"], horizontal=True)
                kategori = st.selectbox("Kategori Akun", daftar_kategori)
                qty_man = st.number_input("Jumlah / Kuantitas (Opsional)", min_value=0, step=1, value=0)
                sat_man = st.text_input("Satuan (Misal: bungkus, cup, unit, m2 - Opsional)")
                keterangan = st.text_input("Keterangan Transaksi")
                nominal = st.number_input("Total Nominal (Rp)", min_value=0.0, step=10000.0, format="%.0f")

                submit_tx = st.form_submit_button("💾 Simpan ke Jurnal")
                if submit_tx:
                    if nominal <= 0 or not keterangan.strip():
                        st.warning("Isi keterangan dan nominal lebih dari 0.")
                    else:
                        ket_full = keterangan.strip()
                        if qty_man > 0:
                            ket_full += f" ({qty_man})" if not sat_man.strip() else f" ({qty_man} {sat_man.strip()})"
                        baru = pd.DataFrame([{
                            "ID": str(uuid.uuid4())[:8],
                            "Tanggal": str(tgl),
                            "Entitas": entitas,
                            "Jenis": jenis,
                            "Kategori": kategori,
                            "Keterangan": ket_full,
                            "Nominal": float(nominal)
                        }])
                        df_gabung = pd.concat([df_transaksi, baru], ignore_index=True)
                        simpan_dataframe_ke_sheet(df_gabung)
                        st.success("✅ Transaksi berhasil disimpan ke Google Sheets!")
                        st.rerun()

        elif mode_input == "📥 Impor dari File Excel / CSV":
            st.write("Unggah file Excel (`.xlsx`) atau `.csv` dengan kolom: `Tanggal`, `Entitas`, `Jenis`, `Kategori`, `Keterangan`, `Nominal`.")
            tpl_bytes, tpl_ext = mesin.buat_template_impor_excel()
            st.download_button(
                label=f"📄 Unduh Contoh Format File ({tpl_ext.upper()})",
                data=tpl_bytes,
                file_name=f"Template_Jurnal_SirGayo.{tpl_ext}",
                key="dl_tpl_excel"
            )
            file_upload = st.file_uploader("Pilih File Excel / CSV", type=["xlsx", "xls", "csv"], key="up_excel_jurnal")
            if file_upload is not None:
                try:
                    if file_upload.name.endswith(".csv"):
                        df_up = pd.read_csv(file_upload)
                    else:
                        df_up = pd.read_excel(file_upload)
                    st.write("Pratinjau Data yang Akan Diimpor:")
                    st.dataframe(df_up.head(10))
                    if st.button("✅ Impor Semua Baris ke Jurnal", key="btn_exec_import"):
                        if "ID" not in df_up.columns:
                            df_up["ID"] = [str(uuid.uuid4())[:8] for _ in range(len(df_up))]
                        df_up_clean = mesin.bersihkan_dataframe(df_up)
                        df_up_clean = df_up_clean[df_up_clean["Nominal"] > 0]
                        df_gabung = pd.concat([df_transaksi, df_up_clean], ignore_index=True)
                        simpan_dataframe_ke_sheet(df_gabung)
                        st.success(f"✅ Berhasil mengimpor {len(df_up_clean)} transaksi ke Google Sheets!")
                        st.rerun()
                except Exception as ex:
                    st.error(f"Gagal membaca file: {ex}")

        # --- TABEL LAPORAN KEUANGAN SEDERHANA (REKAP BULANAN: MASUK, KELUAR, SALDO) ---
        st.divider()
        st.subheader("📊 Rekap Kas Bulanan (Masuk, Keluar & Saldo)")
        filter_rekap_ent = st.selectbox(
            "Filter Rekap Bulanan:",
            ["Gabungan (Semua Entitas)"] + daftar_entitas,
            key="filter_rekap_bulanan_ent"
        )
        df_rekap_bln = mesin.hitung_rekap_bulanan(df_transaksi, filter_rekap_ent)
        if df_rekap_bln.empty:
            st.info("Belum ada data transaksi untuk direkap per bulan.")
        else:
            df_rekap_tampil = df_rekap_bln.copy()
            for kol in ["Masuk", "Keluar", "Selisih", "Saldo"]:
                df_rekap_tampil[kol] = df_rekap_tampil[kol].apply(format_rp)
            st.dataframe(df_rekap_tampil, use_container_width=True, hide_index=True)

    with tab_riwayat:
        filter_ent = st.selectbox("Filter Entitas", ["Semua"] + daftar_entitas, key="filter_riwayat_ent")
        df_tampil = df_transaksi.copy()
        if filter_ent != "Semua":
            df_tampil = df_tampil[df_tampil["Entitas"] == filter_ent]
        df_tampil = df_tampil.sort_values(by="Tanggal", ascending=False).reset_index(drop=True)

        if df_tampil.empty:
            st.info("Belum ada transaksi tercatat.")
        else:
            for urutan, row in df_tampil.iterrows():
                tx_id = row["ID"]
                ukey = f"{urutan}_{tx_id}"
                card_cls = "tx-card-in" if row["Jenis"] == "Pemasukan" else "tx-card-out"
                st.markdown(f"""
                <div class="tx-card {card_cls}">
                    <b>{row['Tanggal']}</b> | <span style="color:#0d47a1;">{row['Entitas']}</span><br>
                    <b>{row['Kategori']}</b> — {row['Keterangan']}<br>
                    <b>{row['Jenis']}: {format_rp(row['Nominal'])}</b>
                </div>
                """, unsafe_allow_html=True)

                col_b1, col_b2 = st.columns(2)
                if col_b1.button("✏️ Koreksi", key=f"btn_edit_{ukey}"):
                    st.session_state.edit_tx_id = tx_id
                    st.session_state.confirm_hapus_id = None
                    st.rerun()
                if col_b2.button("🗑️ Hapus", key=f"btn_del_{ukey}"):
                    st.session_state.confirm_hapus_id = tx_id
                    st.session_state.edit_tx_id = None
                    st.rerun()

                if st.session_state.confirm_hapus_id == tx_id:
                    st.warning(f"Yakin ingin menghapus transaksi '{row['Keterangan']}'?")
                    cy, cn = st.columns(2)
                    if cy.button("✅ YES, Hapus", key=f"yes_del_{ukey}"):
                        df_sisa = df_transaksi[df_transaksi["ID"] != tx_id]
                        simpan_dataframe_ke_sheet(df_sisa)
                        st.session_state.confirm_hapus_id = None
                        st.success("Transaksi dihapus.")
                        st.rerun()
                    if cn.button("❌ NO, Batal", key=f"no_del_{ukey}"):
                        st.session_state.confirm_hapus_id = None
                        st.rerun()

                if st.session_state.edit_tx_id == tx_id:
                    with st.container():
                        st.info("Ubah data transaksi di bawah ini:")
                        e_tgl = st.date_input("Tanggal", value=pd.to_datetime(row["Tanggal"]).date(), min_value=datetime.date(2000, 1, 1), key=f"etgl_{ukey}")
                        idx_ent = daftar_entitas.index(row["Entitas"]) if row["Entitas"] in daftar_entitas else 0
                        e_ent = st.selectbox("Entitas", daftar_entitas, index=idx_ent, key=f"eent_{ukey}")
                        e_jen = st.radio("Jenis", ["Pemasukan", "Pengeluaran"], index=0 if row["Jenis"] == "Pemasukan" else 1, horizontal=True, key=f"ejen_{ukey}")
                        idx_kat = daftar_kategori.index(row["Kategori"]) if row["Kategori"] in daftar_kategori else 0
                        e_kat = st.selectbox("Kategori", daftar_kategori, index=idx_kat, key=f"ekat_{ukey}")
                        e_ket = st.text_input("Keterangan", value=row["Keterangan"], key=f"eket_{ukey}")
                        e_nom = st.number_input("Nominal", value=float(row["Nominal"]), min_value=0.0, step=10000.0, format="%.0f", key=f"enom_{ukey}")

                        st.write("Simpan perubahan ini?")
                        ky, kn = st.columns(2)
                        if ky.button("✅ YES, Simpan Revisi", key=f"yes_ed_{ukey}"):
                            df_transaksi.loc[df_transaksi["ID"] == tx_id, ["Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]] = [
                                str(e_tgl), e_ent, e_jen, e_kat, e_ket.strip(), float(e_nom)
                            ]
                            simpan_dataframe_ke_sheet(df_transaksi)
                            st.session_state.edit_tx_id = None
                            st.success("Revisi berhasil disimpan!")
                            st.rerun()
                        if kn.button("❌ NO, Batal", key=f"no_ed_{ukey}"):
                            st.session_state.edit_tx_id = None
                            st.rerun()

    with tab_entitas:
        st.subheader("➕ Tambah Nama Usaha Baru")
        ent_baru = st.text_input("Nama Unit Usaha Baru", key="inp_ent_baru")
        if st.button("Tambah Entitas", key="btn_add_ent"):
            if ent_baru.strip() and ent_baru.strip() not in daftar_entitas:
                daftar_entitas.append(ent_baru.strip())
                simpan_pengaturan_ke_sheet(daftar_entitas, daftar_kategori)
                st.success("Unit usaha ditambahkan!")
                st.rerun()

        st.divider()
        st.subheader("✏️ Ubah Nama Usaha (Otomatis Update Semua Riwayat)")
        ent_lama = st.selectbox("Pilih Usaha yang Akan Diubah", daftar_entitas, key="sel_ent_lama")
        ent_ganti = st.text_input("Nama Baru Pengganti", key="inp_ent_ganti")
        if st.button("Ajukan Perubahan Nama", key="btn_req_rename"):
            if ent_ganti.strip():
                st.session_state.confirm_rename_entitas = True

        if st.session_state.confirm_rename_entitas:
            st.warning(f"Ubah '{ent_lama}' menjadi '{ent_ganti.strip()}' di seluruh jurnal?")
            ry, rn = st.columns(2)
            if ry.button("✅ YES, Ubah Nama", key="btn_yes_rename"):
                daftar_entitas = [ent_ganti.strip() if x == ent_lama else x for x in daftar_entitas]
                simpan_pengaturan_ke_sheet(daftar_entitas, daftar_kategori)
                if not df_transaksi.empty:
                    df_transaksi.loc[df_transaksi["Entitas"] == ent_lama, "Entitas"] = ent_ganti.strip()
                    simpan_dataframe_ke_sheet(df_transaksi)
                st.session_state.confirm_rename_entitas = False
                st.success("Nama usaha diperbarui!")
                st.rerun()
            if rn.button("❌ NO, Batal", key="btn_no_rename"):
                st.session_state.confirm_rename_entitas = False
                st.rerun()

# ==========================================
# 3. LAPORAN ARUS KAS (MURNI LAPORAN)
# ==========================================
elif st.session_state.menu == "ArusKas":
    tombol_kembali()
    st.header("💸 Laporan Arus Kas")

    ent_ak = st.selectbox("Pilih Laporan:", ["Gabungan (Semua Entitas)"] + daftar_entitas, key="sel_ent_ak")
    c1, c2 = st.columns(2)
    tgl1 = c1.date_input("Dari Tanggal", value=datetime.date(2020, 1, 1), key="ak_t1")
    tgl2 = c2.date_input("Sampai Tanggal", value=datetime.date.today(), key="ak_t2")

    ak = mesin.hitung_arus_kas(df_transaksi, ent_ak, tgl1, tgl2)

    st.subheader("1. Arus Kas dari Aktivitas Operasi")
    st.write(f"• Penerimaan Kas Operasi: **{format_rp(ak['op_masuk'])}**")
    st.write(f"• Pengeluaran Kas Operasi: **({format_rp(ak['op_keluar'])})**")
    st.info(f"**Arus Kas Bersih Aktivitas Operasi: {format_rp(ak['kas_operasi'])}**")

    st.subheader("2. Arus Kas dari Aktivitas Investasi (Aset Tetap)")
    st.write(f"• Penjualan Aset Tetap: **{format_rp(ak['inv_masuk'])}**")
    st.write(f"• Pembelian Aset Tetap / Properti: **({format_rp(ak['inv_keluar'])})**")
    st.info(f"**Arus Kas Bersih Aktivitas Investasi: {format_rp(ak['kas_investasi'])}**")

    st.subheader("3. Arus Kas dari Aktivitas Pendanaan")
    st.write(f"• Modal Masuk / Pinjaman Diterima: **{format_rp(ak['dan_masuk'])}**")
    st.write(f"• Bayar Hutang / Prive: **({format_rp(ak['dan_keluar'])})**")
    st.info(f"**Arus Kas Bersih Aktivitas Pendanaan: {format_rp(ak['kas_pendanaan'])}**")

    st.success(f"### Kenaikan / (Penurunan) Kas Bersih: {format_rp(ak['kenaikan_kas'])}")

# ==========================================
# 4. LAPORAN LABA RUGI (MURNI LAPORAN)
# ==========================================
elif st.session_state.menu == "LabaRugi":
    tombol_kembali()
    st.header("📈 Laporan Laba Rugi")

    ent_lr = st.selectbox("Pilih Laporan:", ["Gabungan (Semua Entitas)"] + daftar_entitas, key="sel_ent_lr")
    c1, c2 = st.columns(2)
    tgl1 = c1.date_input("Dari Tanggal", value=datetime.date(datetime.date.today().year, 1, 1), key="lr_t1")
    tgl2 = c2.date_input("Sampai Tanggal", value=datetime.date.today(), key="lr_t2")

    lr = mesin.hitung_laba_rugi(df_transaksi, ent_lr, tgl1, tgl2)

    st.subheader("Pendapatan Usaha & Lainnya")
    if lr["rincian_pendapatan"].empty:
        st.write("Tidak ada pendapatan pada periode ini.")
    else:
        for _, r in lr["rincian_pendapatan"].iterrows():
            st.write(f"• {r['Kategori']}: **{format_rp(r['Nominal'])}**")
    st.write(f"**Total Pendapatan: {format_rp(lr['total_pendapatan'])}**")

    st.divider()
    st.subheader("Beban-Beban Operasional")
    if lr["rincian_beban"].empty:
        st.write("Tidak ada beban pada periode ini.")
    else:
        for _, r in lr["rincian_beban"].iterrows():
            st.write(f"• {r['Kategori']}: **{format_rp(r['Nominal'])}**")
    st.write(f"**Total Beban: {format_rp(lr['total_beban'])}**")

    st.divider()
    if lr["laba_bersih"] >= 0:
        st.success(f"### LABA BERSIH: {format_rp(lr['laba_bersih'])}")
    else:
        st.error(f"### RUGI BERSIH: {format_rp(lr['laba_bersih'])}")

# ==========================================
# 5. NERACA / LAPORAN POSISI KEUANGAN (SAK)
# ==========================================
elif st.session_state.menu == "Neraca":
    tombol_kembali()
    st.header("⚖️ Neraca (Laporan Posisi Keuangan)")
    st.caption("Disusun sesuai Standar Akuntansi Keuangan (SAK) dari seluruh pencatatan Jurnal Umum.")

    ent_nr = st.selectbox("Pilih Entitas Neraca:", ["Gabungan (Semua Entitas)"] + daftar_entitas, key="sel_ent_nr")
    per_tgl = st.date_input("Posisi Per Tanggal:", value=datetime.date.today(), key="nr_tgl")

    nr = mesin.hitung_neraca(df_transaksi, ent_nr, per_tgl)

    st.subheader("A. ASET (AKTIVA)")
    st.write("**1. Aset Lancar**")
    st.write(f"• Kas dan Setara Kas: **{format_rp(nr['kas_setara_kas'])}**")
    st.write(f"• Piutang Usaha: **{format_rp(nr['piutang_usaha'])}**")

    st.write("**2. Aset Tetap & Properti**")
    st.write(f"• Tanah, Bangunan & Aset Tetap: **{format_rp(nr['aset_tetap'])}**")
    if not nr["rincian_aset_tetap"].empty:
        with st.expander("Lihat Rincian Aset Tetap & Properti"):
            for _, r in nr["rincian_aset_tetap"].iterrows():
                st.write(f"- [{r['Tanggal']}] {r['Keterangan']} ({r['Entitas']}): **{format_rp(r['Nominal'])}**")

    st.info(f"### TOTAL ASET: {format_rp(nr['total_aset'])}")

    st.divider()
    st.subheader("B. LIABILITAS (HUTANG) & EKUITAS (MODAL)")
    st.write("**1. Liabilitas (Kewajiban / Hutang)**")
    st.write(f"• Hutang / Pinjaman: **{format_rp(nr['total_hutang'])}**")

    st.write("**2. Ekuitas (Modal)**")
    st.write(f"• Modal Disetor Bersih: **{format_rp(nr['modal_bersih'])}**")
    st.write(f"• Laba Ditahan / Laba Berjalan: **{format_rp(nr['laba_ditahan'])}**")
    st.write(f"• *Total Ekuitas*: **{format_rp(nr['total_ekuitas'])}**")

    st.success(f"### TOTAL LIABILITAS & EKUITAS: {format_rp(nr['total_pasiva'])}")

    file_bytes, ext = mesin.ekspor_neraca_excel(nr, ent_nr, per_tgl)
    st.download_button(
        label=f"📥 Unduh Neraca ({ext.upper()})",
        data=file_bytes,
        file_name=f"Neraca_{ent_nr.replace(' ', '_')}_{per_tgl}.{ext}",
        key="dl_neraca_btn"
    )

# ==========================================
# 6. MODUL BAGI HASIL
# ==========================================
elif st.session_state.menu == "BagiHasil":
    tombol_kembali()
    st.header("🤝 Modul Bagi Hasil Usaha")

    ent_bh = st.selectbox("Pilih Unit Usaha:", daftar_entitas, key="sel_ent_bh")
    c1, c2 = st.columns(2)
    t1 = c1.date_input("Periode Mulai", value=datetime.date(datetime.date.today().year, datetime.date.today().month, 1), key="bh_t1")
    t2 = c2.date_input("Periode Akhir", value=datetime.date.today(), key="bh_t2")

    lr_bh = mesin.hitung_laba_rugi(df_transaksi, ent_bh, t1, t2)
    laba_dasar = max(0.0, lr_bh["laba_bersih"])
    st.info(f"Laba Bersih {ent_bh} periode terpilih: **{format_rp(lr_bh['laba_bersih'])}**")

    porsi_pengelola = st.slider("Persentase Pengelola / Mitra (%)", 0, 100, 40, key="sl_bh")
    porsi_pemilik = 100 - porsi_pengelola

    nom_pengelola = laba_dasar * (porsi_pengelola / 100.0)
    nom_pemilik = laba_dasar * (porsi_pemilik / 100.0)

    st.write(f"• Bagian Pengelola ({porsi_pengelola}%): **{format_rp(nom_pengelola)}**")
    st.write(f"• Bagian Pemilik Modal ({porsi_pemilik}%): **{format_rp(nom_pemilik)}**")

    if st.button("💾 Catat Pembayaran Bagi Hasil Pengelola ke Jurnal", key="btn_save_bh"):
        if nom_pengelola > 0:
            baru = pd.DataFrame([{
                "ID": str(uuid.uuid4())[:8],
                "Tanggal": str(datetime.date.today()),
                "Entitas": ent_bh,
                "Jenis": "Pengeluaran",
                "Kategori": "Beban Bagi Hasil",
                "Keterangan": f"Bagi Hasil Pengelola ({porsi_pengelola}%) periode {t1} s.d {t2}",
                "Nominal": float(nom_pengelola)
            }])
            df_gabung = pd.concat([df_transaksi, baru], ignore_index=True)
            simpan_dataframe_ke_sheet(df_gabung)
            st.success("Bagi hasil berhasil dicatat ke Jurnal Umum!")
            st.rerun()
        else:
            st.warning("Laba bersih 0 atau rugi, tidak ada bagi hasil yang dibagikan.")

# ==========================================
# 7. MODUL PENGGAJIAN
# ==========================================
elif st.session_state.menu == "Penggajian":
    tombol_kembali()
    st.header("👥 Modul Penggajian")

    with st.form("form_gaji", clear_on_submit=True):
        tgl_gaji = st.date_input("Tanggal Pembayaran Gaji", value=datetime.date.today())
        ent_gaji = st.selectbox("Beban Unit Usaha:", daftar_entitas)
        nama_karyawan = st.text_input("Nama Karyawan / Penerima")
        gaji_pokok = st.number_input("Gaji Pokok (Rp)", min_value=0.0, step=50000.0, format="%.0f")
        bonus = st.number_input("Bonus / Lembur (Rp)", min_value=0.0, step=25000.0, format="%.0f")
        potongan = st.number_input("Potongan Kasbon / Lainnya (Rp)", min_value=0.0, step=25000.0, format="%.0f")

        total_gaji = max(0.0, gaji_pokok + bonus - potongan)
        st.write(f"**Total Gaji Dibayarkan: {format_rp(total_gaji)}**")

        if st.form_submit_button("💾 Simpan Penggajian ke Jurnal"):
            if total_gaji > 0 and nama_karyawan.strip():
                baru = pd.DataFrame([{
                    "ID": str(uuid.uuid4())[:8],
                    "Tanggal": str(tgl_gaji),
                    "Entitas": ent_gaji,
                    "Jenis": "Pengeluaran",
                    "Kategori": "Beban Gaji & Upah",
                    "Keterangan": f"Gaji {nama_karyawan.strip()} (Pokok: {gaji_pokok:,.0f}, Bonus: {bonus:,.0f}, Pot: {potongan:,.0f})",
                    "Nominal": float(total_gaji)
                }])
                df_gabung = pd.concat([df_transaksi, baru], ignore_index=True)
                simpan_dataframe_ke_sheet(df_gabung)
                st.success("Slip gaji berhasil dicatat ke Jurnal Umum!")
                st.rerun()
            else:
                st.warning("Lengkapi nama karyawan dan nominal gaji.")
