import streamlit as st
import pandas as pd
import datetime
import uuid
import json
import re
import io
import gspread
from google.oauth2.service_account import Credentials

st.set_page_config(
    page_title="Jurnal Harian SirGayo",
    page_icon="📒",
    layout="centered"
)

ENTITAS_DEFAULT = [
    "Pribadi dan Gaji",
    "Deplafon",
    "SirGayo Ikan Segar",
    "SirGayo Coffee",
    "SirGayo Digital"
]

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

st.markdown("""
<style>
    .banner-box {
        background: linear-gradient(135deg, #0d47a1 0%, #1b5e20 100%);
        padding: 16px;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 14px;
    }
    .banner-title {
        font-size: 19px;
        font-weight: 800;
        margin: 0;
    }
    .banner-sub {
        font-size: 12px;
        opacity: 0.9;
        margin-top: 3px;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 600;
    }
    .tx-card {
        background-color: #f8f9fa;
        border-left: 5px solid #0d47a1;
        padding: 10px 12px;
        border-radius: 8px;
        margin-bottom: 6px;
        color: #111;
        font-size: 14px;
    }
    .tx-in { border-left-color: #2e7d32; }
    .tx-out { border-left-color: #c62828; }
</style>
""", unsafe_allow_html=True)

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
    return client.open("KasTerpadu_DB")

def bersihkan_df(df):
    kolom = ["ID", "Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]
    if df is None or df.empty:
        return pd.DataFrame(columns=kolom)
    for c in kolom:
        if c not in df.columns:
            df[c] = ""
    df = df[kolom].copy()
    df["ID"] = df["ID"].astype(str).str.strip()
    for i in range(len(df)):
        if not df.iloc[i]["ID"] or df.iloc[i]["ID"] == "nan":
            df.iat[i, 0] = f"TX{i+1:04d}"
    if df["ID"].duplicated().any():
        df["ID"] = [f"{val}_{i}" for i, val in enumerate(df["ID"])]
    df["Tanggal"] = pd.to_datetime(df["Tanggal"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["Tanggal"] = df["Tanggal"].fillna(pd.Timestamp.today().strftime("%Y-%m-%d"))
    df["Entitas"] = df["Entitas"].astype(str).str.strip()
    df["Jenis"] = df["Jenis"].astype(str).str.strip()
    df["Kategori"] = df["Kategori"].astype(str).str.strip()
    df["Keterangan"] = df["Keterangan"].astype(str).str.strip()
    df["Nominal"] = pd.to_numeric(df["Nominal"], errors="coerce").fillna(0.0)
    return df

def simpan_pengaturan(entitas_list, kategori_list):
    sh = init_gsheets()
    ws_set = sh.worksheet("Pengaturan")
    ws_set.clear()
    rows = [["Tipe", "Nilai"]]
    for e in entitas_list:
        rows.append(["Entitas", e])
    for k in kategori_list:
        rows.append(["Kategori", k])
    ws_set.update(rows)

def muat_data():
    sh = init_gsheets()
    ws_tx = sh.sheet1
    records = ws_tx.get_all_records()
    if not records:
        headers = ["ID", "Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]
        ws_tx.clear()
        ws_tx.append_row(headers)
        df_tx = pd.DataFrame(columns=headers)
    else:
        df_tx = bersihkan_df(pd.DataFrame(records))

    try:
        ws_set = sh.worksheet("Pengaturan")
    except gspread.WorksheetNotFound:
        ws_set = sh.add_worksheet(title="Pengaturan", rows=100, cols=5)
        ws_set.append_row(["Tipe", "Nilai"])
        for e in ENTITAS_DEFAULT:
            ws_set.append_row(["Entitas", e])
        for k in KATEGORI_DEFAULT:
            ws_set.append_row(["Kategori", k])

    set_records = ws_set.get_all_records()
    entitas_list = [r["Nilai"] for r in set_records if r.get("Tipe") == "Entitas" and r.get("Nilai")]
    kategori_list = [r["Nilai"] for r in set_records if r.get("Tipe") == "Kategori" and r.get("Nilai")]

    perlu_update_set = False
    for e_def in ENTITAS_DEFAULT:
        if e_def not in entitas_list:
            entitas_list.append(e_def)
            perlu_update_set = True
    for k_def in KATEGORI_DEFAULT:
        if k_def not in kategori_list:
            kategori_list.append(k_def)
            perlu_update_set = True

    if perlu_update_set:
        simpan_pengaturan(entitas_list, kategori_list)

    return df_tx, entitas_list, kategori_list

def simpan_tx(df):
    sh = init_gsheets()
    ws_tx = sh.sheet1
    df_clean = bersihkan_df(df)
    ws_tx.clear()
    ws_tx.update([df_clean.columns.tolist()] + df_clean.values.tolist())

def parse_input_pintar(teks):
    if not teks or not teks.strip():
        return {"keterangan": "", "qty": 1, "satuan": "", "nominal": 0.0, "jenis": "Pengeluaran"}

    asli = teks.strip()
    lower = asli.lower()

    kata_masuk = ["terima", "jual", "penjualan", "omzet", "omset", "gaji", "honor", "modal", "pinjam", "pemasukan", "masuk", "dapat", "setor"]
    jenis = "Pemasukan" if any(k in lower for k in kata_masuk) else "Pengeluaran"

    satuan_pattern = r'\b(\d+(?:[.,]\d+)?)\s*(pcs|bungkus|bks|kg|gram|gr|liter|ltr|cup|gelas|kotak|box|dus|porsi|unit|buah|batang|sak|karung|lusin|botol|kaleng|paket|meter|m2)\b'
    qty = 1
    satuan = ""
    m_qty = re.search(satuan_pattern, lower)
    if m_qty:
        q_val = float(m_qty.group(1).replace(",", "."))
        qty = int(q_val) if q_val.is_integer() else q_val
        satuan = m_qty.group(2)

    uang_pattern = r'(?:rp\.?\s*)?(\d+(?:[.,]\d+)?)\s*(juta|jt|ribu|rb|ratus)\b'
    nominal = 0.0
    m_uang = list(re.finditer(uang_pattern, lower))
    if m_uang:
        m = m_uang[-1]
        angka_str = m.group(1).replace(",", ".")
        if "." in m.group(1) and len(m.group(1).split(".")[-1]) == 3:
            angka_str = m.group(1).replace(".", "")
        angka = float(angka_str)
        pengali = m.group(2)
        if pengali in ["juta", "jt"]:
            nominal = angka * 1_000_000
        elif pengali in ["ribu", "rb"]:
            nominal = angka * 1_000
        elif pengali == "ratus":
            nominal = angka * 100
    else:
        teks_no_qty = re.sub(satuan_pattern, "", lower)
        angka_biasa = re.findall(r'(?:rp\.?\s*)?(\d{1,3}(?:[.,]\d{3})+|\d{3,})', teks_no_qty)
        if angka_biasa:
            nominal = float(angka_biasa[-1].replace(".", "").replace(",", ""))

    if ("@" in lower or "satuan" in lower or "per " in lower) and qty > 1 and nominal > 0:
        nominal = qty * nominal

    return {
        "keterangan": asli,
        "qty": qty,
        "satuan": satuan,
        "nominal": float(nominal),
        "jenis": jenis
    }

def hitung_rekap_bulanan(df, entitas_pilihan="Semua Entitas"):
    data = df.copy() if entitas_pilihan == "Semua Entitas" else df[df["Entitas"] == entitas_pilihan].copy()
    if data.empty:
        return pd.DataFrame(columns=["Bulan", "Uang Masuk", "Uang Keluar", "Selisih", "Saldo"])

    data["Bulan"] = data["Tanggal"].str.slice(0, 7)
    rows = []
    saldo_berjalan = 0.0
    for bln in sorted(data["Bulan"].unique()):
        sub = data[data["Bulan"] == bln]
        masuk = sub[sub["Jenis"] == "Pemasukan"]["Nominal"].sum()
        keluar = sub[sub["Jenis"] == "Pengeluaran"]["Nominal"].sum()
        selisih = masuk - keluar
        saldo_berjalan += selisih
        rows.append({
            "Bulan": bln,
            "Uang Masuk": masuk,
            "Uang Keluar": keluar,
            "Selisih": selisih,
            "Saldo": saldo_berjalan
        })
    return pd.DataFrame(rows).iloc[::-1].reset_index(drop=True)

def buat_template_excel():
    contoh = pd.DataFrame([
        {
            "Tanggal": "2026-12-23",
            "Entitas": "SirGayo Coffee",
            "Jenis": "Pemasukan",
            "Kategori": "Penjualan / Pendapatan Usaha",
            "Keterangan": "Penjualan kopi 20 cup",
            "Nominal": 300000
        },
        {
            "Tanggal": "2026-12-23",
            "Entitas": "SirGayo Ikan Segar",
            "Jenis": "Pengeluaran",
            "Kategori": "HPP / Bahan Baku",
            "Keterangan": "Beli es balok 5 batang",
            "Nominal": 75000
        }
    ])
    try:
        out = io.BytesIO()
        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            contoh.to_excel(writer, sheet_name="Template_Jurnal", index=False)
        return out.getvalue(), "xlsx"
    except Exception:
        return contoh.to_csv(index=False).encode("utf-8-sig"), "csv"

def format_rp(angka):
    return f"Rp {angka:,.0f}".replace(",", ".")

if "confirm_hapus_id" not in st.session_state:
    st.session_state.confirm_hapus_id = None
if "edit_tx_id" not in st.session_state:
    st.session_state.edit_tx_id = None
if "confirm_rename_ent" not in st.session_state:
    st.session_state.confirm_rename_ent = False

try:
    df_tx, daftar_entitas, daftar_kategori = muat_data()
except Exception as e:
    st.error(f"Gagal terhubung ke Google Sheets KasTerpadu_DB: {e}")
    st.stop()

st.markdown("""
<div class="banner-box">
    <p class="banner-title">📒 JURNAL HARIAN SIRGAYO</p>
    <p class="banner-sub">Pencatatan Cepat Uang Masuk, Keluar & Saldo Multi-Usaha</p>
</div>
""", unsafe_allow_html=True)

tab_input, tab_riwayat, tab_usaha = st.tabs([
    "➕ Input & Rekap Saldo", "📜 Riwayat & Koreksi", "🏢 Kelola Usaha"
])

with tab_input:
    mode = st.radio(
        "Metode Input:",
        ["🎙️ Ketik / Suara Pintar", "📋 Form Manual", "📥 Impor Excel / CSV"],
        horizontal=True,
        key="mode_in"
    )

    if mode == "🎙️ Ketik / Suara Pintar":
        st.caption("Ketuk kolom teks lalu tekan ikon Mikrofon HP. Contoh: 'Bus listrik 10 rb' atau 'Jual kopi 15 cup 225 ribu'.")
        c_t1, c_t2 = st.columns(2)
        tgl_p = c_t1.date_input("Tanggal", value=datetime.date.today(), min_value=datetime.date(2000, 1, 1), key="tgl_p")
        ent_p = c_t2.selectbox("Unit Usaha", daftar_entitas, key="ent_p")
        kat_p = st.selectbox("Kategori", daftar_kategori, key="kat_p")
        teks_p = st.text_input("Ucapkan / Ketik Transaksi:", placeholder="Contoh: Beli ikan 3 kg 90 rb", key="teks_p")

        det = parse_input_pintar(teks_p)
        if teks_p.strip():
            m1, m2, m3 = st.columns(3)
            m1.metric("Arus", det["jenis"])
            m2.metric("Jumlah", f"{det['qty']} {det['satuan']}" if det["satuan"] else "-")
            m3.metric("Rupiah", format_rp(det["nominal"]))

        jen_konf = st.radio("Jenis:", ["Pemasukan", "Pengeluaran"], index=0 if det["jenis"] == "Pemasukan" else 1, horizontal=True, key="jen_k")
        nom_konf = st.number_input("Nominal (Rp):", value=float(det["nominal"]), min_value=0.0, step=5000.0, format="%.0f", key="nom_k")

        if st.button("💾 Simpan ke Jurnal", key="save_p"):
            if nom_konf <= 0 or not teks_p.strip():
                st.warning("Isi transaksi dan pastikan nominal > 0.")
            else:
                baru = pd.DataFrame([{
                    "ID": str(uuid.uuid4())[:8],
                    "Tanggal": str(tgl_p),
                    "Entitas": ent_p,
                    "Jenis": jen_konf,
                    "Kategori": kat_p,
                    "Keterangan": det["keterangan"],
                    "Nominal": float(nom_konf)
                }])
                simpan_tx(pd.concat([df_tx, baru], ignore_index=True))
                st.success("✅ Tersimpan!")
                st.rerun()

    elif mode == "📋 Form Manual":
        with st.form("form_manual", clear_on_submit=True):
            c_m1, c_m2 = st.columns(2)
            tgl_m = c_m1.date_input("Tanggal", value=datetime.date.today(), min_value=datetime.date(2000, 1, 1))
            ent_m = c_m2.selectbox("Unit Usaha", daftar_entitas)
            jen_m = st.radio("Jenis", ["Pemasukan", "Pengeluaran"], horizontal=True)
            kat_m = st.selectbox("Kategori", daftar_kategori)
            c_q1, c_q2 = st.columns(2)
            qty_m = c_q1.number_input("Jumlah (Opsional)", min_value=0, step=1, value=0)
            sat_m = c_q2.text_input("Satuan (kg, cup, pcs)")
            ket_m = st.text_input("Keterangan")
            nom_m = st.number_input("Nominal (Rp)", min_value=0.0, step=10000.0, format="%.0f")

            if st.form_submit_button("💾 Simpan Manual"):
                if nom_m <= 0 or not ket_m.strip():
                    st.warning("Lengkapi keterangan dan nominal.")
                else:
                    ket_jadi = ket_m.strip()
                    if qty_m > 0:
                        ket_jadi += f" ({qty_m} {sat_m.strip()})".replace(" )", ")")
                    baru = pd.DataFrame([{
                        "ID": str(uuid.uuid4())[:8],
                        "Tanggal": str(tgl_m),
                        "Entitas": ent_m,
                        "Jenis": jen_m,
                        "Kategori": kat_m,
                        "Keterangan": ket_jadi,
                        "Nominal": float(nom_m)
                    }])
                    simpan_tx(pd.concat([df_tx, baru], ignore_index=True))
                    st.success("✅ Tersimpan!")
                    st.rerun()

    elif mode == "📥 Impor Excel / CSV":
        st.caption("Kolom wajib: Tanggal, Entitas, Jenis, Kategori, Keterangan, Nominal")
        tpl_bytes, tpl_ext = buat_template_excel()
        st.download_button(
            label=f"📄 Unduh Contoh Template ({tpl_ext.upper()})",
            data=tpl_bytes,
            file_name=f"Template_Jurnal_SirGayo.{tpl_ext}",
            key="dl_tpl_btn"
        )
        up_file = st.file_uploader("Pilih File Excel / CSV", type=["xlsx", "xls", "csv"], key="up_f")
        if up_file is not None:
            try:
                df_up = pd.read_csv(up_file) if up_file.name.endswith(".csv") else pd.read_excel(up_file)
                st.dataframe(df_up.head(5))
                if st.button("✅ Impor Sekarang", key="btn_imp"):
                    if "ID" not in df_up.columns:
                        df_up["ID"] = [str(uuid.uuid4())[:8] for _ in range(len(df_up))]
                    df_up_clean = bersihkan_df(df_up)
                    df_up_clean = df_up_clean[df_up_clean["Nominal"] > 0]
                    simpan_tx(pd.concat([df_tx, df_up_clean], ignore_index=True))
                    st.success(f"✅ {len(df_up_clean)} data diimpor!")
                    st.rerun()
            except Exception as ex:
                st.error(f"Gagal membaca file: {ex}")

    st.divider()
    st.subheader("📊 Laporan Sederhana Per Bulan")
    pil_rekap = st.selectbox("Pilih Unit Usaha:", ["Semua Entitas"] + daftar_entitas, key="pil_rekap")

    df_sub_ringkas = df_tx if pil_rekap == "Semua Entitas" else df_tx[df_tx["Entitas"] == pil_rekap]
    tot_in = df_sub_ringkas[df_sub_ringkas["Jenis"] == "Pemasukan"]["Nominal"].sum()
    tot_out = df_sub_ringkas[df_sub_ringkas["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    saldo_akhir = tot_in - tot_out

    s1, s2, s3 = st.columns(3)
    s1.metric("Total Masuk", format_rp(tot_in))
    s2.metric("Total Keluar", format_rp(tot_out))
    s3.metric("Saldo Akhir", format_rp(saldo_akhir))

    df_rekap = hitung_rekap_bulanan(df_tx, pil_rekap)
    if df_rekap.empty:
        st.info("Belum ada transaksi untuk direkap.")
    else:
        df_show = df_rekap.copy()
        for col in ["Uang Masuk", "Uang Keluar", "Selisih", "Saldo"]:
            df_show[col] = df_show[col].apply(format_rp)
        st.dataframe(df_show, use_container_width=True, hide_index=True)

with tab_riwayat:
    pil_riw = st.selectbox("Filter Usaha:", ["Semua Entitas"] + daftar_entitas, key="pil_riw")
    df_riw = df_tx if pil_riw == "Semua Entitas" else df_tx[df_tx["Entitas"] == pil_riw]
    df_riw = df_riw.sort_values(by="Tanggal", ascending=False).reset_index(drop=True)

    if df_riw.empty:
        st.info("Belum ada catatan transaksi.")
    else:
        for idx, row in df_riw.iterrows():
            tx_id = row["ID"]
            ukey = f"{idx}_{tx_id}"
            cls = "tx-in" if row["Jenis"] == "Pemasukan" else "tx-out"
            st.markdown(f"""
            <div class="tx-card {cls}">
                <b>{row['Tanggal']}</b> | <span style="color:#0d47a1;">{row['Entitas']}</span><br>
                <b>{row['Kategori']}</b> — {row['Keterangan']}<br>
                <b>{row['Jenis']}: {format_rp(row['Nominal'])}</b>
            </div>
            """, unsafe_allow_html=True)

            b1, b2 = st.columns(2)
            if b1.button("✏️ Koreksi", key=f"ed_{ukey}"):
                st.session_state.edit_tx_id = tx_id
                st.session_state.confirm_hapus_id = None
                st.rerun()
            if b2.button("🗑️ Hapus", key=f"dl_{ukey}"):
                st.session_state.confirm_hapus_id = tx_id
                st.session_state.edit_tx_id = None
                st.rerun()

            if st.session_state.confirm_hapus_id == tx_id:
                st.warning(f"Hapus '{row['Keterangan']}'?")
                y1, n1 = st.columns(2)
                if y1.button("✅ YES", key=f"ydl_{ukey}"):
                    simpan_tx(df_tx[df_tx["ID"] != tx_id])
                    st.session_state.confirm_hapus_id = None
                    st.rerun()
                if n1.button("❌ NO", key=f"ndl_{ukey}"):
                    st.session_state.confirm_hapus_id = None
                    st.rerun()

            if st.session_state.edit_tx_id == tx_id:
                e_tgl = st.date_input("Tanggal", value=pd.to_datetime(row["Tanggal"]).date(), min_value=datetime.date(2000, 1, 1), key=f"et_{ukey}")
                e_ent = st.selectbox("Usaha", daftar_entitas, index=daftar_entitas.index(row["Entitas"]) if row["Entitas"] in daftar_entitas else 0, key=f"ee_{ukey}")
                e_jen = st.radio("Jenis", ["Pemasukan", "Pengeluaran"], index=0 if row["Jenis"] == "Pemasukan" else 1, horizontal=True, key=f"ej_{ukey}")
                e_kat = st.selectbox("Kategori", daftar_kategori, index=daftar_kategori.index(row["Kategori"]) if row["Kategori"] in daftar_kategori else 0, key=f"ek_{ukey}")
                e_ket = st.text_input("Keterangan", value=row["Keterangan"], key=f"eq_{ukey}")
                e_nom = st.number_input("Nominal", value=float(row["Nominal"]), min_value=0.0, step=5000.0, format="%.0f", key=f"en_{ukey}")

                y2, n2 = st.columns(2)
                if y2.button("✅ YES, Simpan", key=f"yed_{ukey}"):
                    df_tx.loc[df_tx["ID"] == tx_id, ["Tanggal", "Entitas", "Jenis", "Kategori", "Keterangan", "Nominal"]] = [
                        str(e_tgl), e_ent, e_jen, e_kat, e_ket.strip(), float(e_nom)
                    ]
                    simpan_tx(df_tx)
                    st.session_state.edit_tx_id = None
                    st.rerun()
                if n2.button("❌ NO, Batal", key=f"ned_{ukey}"):
                    st.session_state.edit_tx_id = None
                    st.rerun()

with tab_usaha:
    st.subheader("➕ Tambah Usaha Baru")
    u_baru = st.text_input("Nama Usaha Baru", key="u_baru")
    if st.button("Tambah Usaha", key="btn_u_baru"):
        if u_baru.strip() and u_baru.strip() not in daftar_entitas:
            daftar_entitas.append(u_baru.strip())
            simpan_pengaturan(daftar_entitas, daftar_kategori)
            st.success("Ditambahkan!")
            st.rerun()

    st.divider()
    st.subheader("✏️ Ubah Nama Usaha")
    u_lama = st.selectbox("Pilih Usaha:", daftar_entitas, key="u_lama")
    u_ganti = st.text_input("Nama Pengganti:", key="u_ganti")
    if st.button("Ubah Nama Usaha", key="btn_u_ganti"):
        if u_ganti.strip():
            st.session_state.confirm_rename_ent = True

    if st.session_state.confirm_rename_ent:
        st.warning(f"Ubah '{u_lama}' menjadi '{u_ganti.strip()}'?")
        ry, rn = st.columns(2)
        if ry.button("✅ YES", key="ry_ent"):
            daftar_entitas = [u_ganti.strip() if x == u_lama else x for x in daftar_entitas]
            simpan_pengaturan(daftar_entitas, daftar_kategori)
            if not df_tx.empty:
                df_tx.loc[df_tx["Entitas"] == u_lama, "Entitas"] = u_ganti.strip()
                simpan_tx(df_tx)
            st.session_state.confirm_rename_ent = False
            st.rerun()
        if rn.button("❌ NO", key="rn_ent"):
            st.session_state.confirm_rename_ent = False
            st.rerun()
