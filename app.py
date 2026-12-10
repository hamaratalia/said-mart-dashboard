from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Dashboard Said Mart", page_icon="🛒", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "Data_Penjualan_dan_Pareto_Said_Mart.xlsx"
BULAN = ["Agustus", "September", "Oktober", "November"]
BULAN_NO = {b: i + 8 for i, b in enumerate(BULAN)}


# ---------- pembersihan angka ----------
def num(v, scale=False):
    """Ubah nilai sel jadi angka.
    - teks format Indonesia ('1.574.637', '31,08%', '-', '(5524,35)') dibaca benar
    - angka Okt-Nov yang salah terbaca (954.800 -> 954,8) dikalikan 1000
    """
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return 0.0
    if isinstance(v, str):
        s = v.strip()
        if s in ("-", ""):
            return 0.0
        neg = s.startswith("(") and s.endswith(")")
        if neg:
            s = s[1:-1]
        if s.endswith("%"):
            return float(s[:-1].replace(".", "").replace(",", ".")) / 100
        if "," in s or s.count(".") != 1 or len(s.split(".")[-1]) == 3:
            x = float(s.replace(".", "").replace(",", "."))
        else:
            x = float(s)
        return -x if neg else x
    v = float(v)
    if scale and 0 < v < 1000:
        v = round(v * 1000)
    return v


@st.cache_data(show_spinner="Membaca & membersihkan data...")
def load(file):
    # 1) ringkasan per bulan  -> kartu KPI & metode bayar
    m = pd.read_excel(file, sheet_name="Total per bulan (Penjualan)").iloc[:4]
    ringkasan = pd.DataFrame(
        {
            "Bulan": m["Bulan"],
            "Total": m["Total"].astype(float),
            "HPP": m["HPP"].astype(float),
            "Margin": m["Margin"].astype(float),
            "Struk": m["Struk"].astype(float),
            "Cash": m["Cash"].astype(float),
            "E-Money": m["E-Money"].astype(float),
            "Voucher": m["Voucher"].astype(float),
            "Gift": m["Gift"].astype(float),
            "Item": m["Jumlah Item"].astype(float),
            "Qty": m["Jumlah Barang (QTY)"].astype(float),
        }
    )

    # 2) harian -> tren (tanggal Okt-Nov di file asli terbalik, jadi dibuat dari urutan baris)
    d = pd.read_excel(file, sheet_name="Penjualan Ags-Nov", usecols="A:T")
    d = d.dropna(subset=["Tanggal"])
    urut, rows = {}, []
    for _, r in d.iterrows():
        b = r["Bulan"]
        urut[b] = urut.get(b, 0) + 1
        sc = b in ("Oktober", "November")
        rows.append(
            {
                "Tanggal": pd.Timestamp(2026, BULAN_NO[b], urut[b]),
                "Bulan": b,
                "Total": num(r["Total"], sc),
                "Margin": num(r["Margin"], sc),
                "Struk": num(r["Struk"]),
            }
        )
    harian = pd.DataFrame(rows)

    # 3) pareto barang -> digabung per nama barang per bulan
    p = pd.read_excel(file, sheet_name="Pareto Ags-Nov", usecols="A:Q")
    p = p.dropna(subset=["Nama Barang"])
    out = []
    for _, r in p.iterrows():
        sc = r["Bulan"] in ("Oktober", "November")
        out.append(
            {
                "Barang": str(r["Nama Barang"]).strip(),
                "Bulan": r["Bulan"],
                "Qty": num(r["Qty"]),
                "Omzet": num(r["Penjualan"], sc),
                "Margin": num(r["Margin Rp"]),
            }
        )
    barang = pd.DataFrame(out)
    return ringkasan, harian, barang


def rp(x):
    return "Rp {:,.0f}".format(x).replace(",", ".")


def jt(x):
    return f"{x/1e6:,.1f} jt".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------- sumber data ----------
st.sidebar.title("🛒 Said Mart")
upload = st.sidebar.file_uploader("Ganti file Excel (opsional)", type="xlsx")
if upload is not None:
    sumber = upload
elif DATA_PATH.exists():
    sumber = DATA_PATH
else:
    st.error(f"File data tidak ditemukan: {DATA_PATH}. Upload lewat sidebar.")
    st.stop()

ringkasan, harian, barang = load(sumber)

pilih = st.sidebar.radio("Bulan", ["Semua"] + BULAN)
aktif = BULAN if pilih == "Semua" else [pilih]

R = ringkasan[ringkasan["Bulan"].isin(aktif)]
H = harian[harian["Bulan"].isin(aktif)]
B = barang[barang["Bulan"].isin(aktif)]

# ---------- KPI ----------
st.title("Dashboard Penjualan Said Mart")
st.caption("Agustus – November 2026")

tot, mg, st_ = R["Total"].sum(), R["Margin"].sum(), R["Struk"].sum()
delta = None
if pilih in BULAN[1:]:
    prev = ringkasan.loc[ringkasan["Bulan"] == BULAN[BULAN.index(pilih) - 1], "Total"].iloc[0]
    delta = f"{(tot - prev) / prev * 100:+.1f}% vs {BULAN[BULAN.index(pilih) - 1]}"

c = st.columns(5)
c[0].metric("Total penjualan", rp(tot), delta)
c[1].metric("Margin", rp(mg), f"{mg / tot * 100:.1f}% dari omzet", delta_color="off")
c[2].metric("Jumlah struk", f"{st_:,.0f}".replace(",", "."))
c[3].metric("Rata-rata / struk", rp(tot / st_))
c[4].metric("Barang terjual", f"{R['Qty'].sum():,.0f}".replace(",", "."))

# ---------- tren & pembayaran ----------
a, b = st.columns([2, 1])
with a:
    st.subheader("Tren penjualan harian")
    fig = go.Figure()
    fig.add_scatter(x=H["Tanggal"], y=H["Total"], name="Penjualan", fill="tozeroy", line_shape="spline")
    fig.add_scatter(x=H["Tanggal"], y=H["Margin"], name="Margin", line_shape="spline")
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified", legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")
with b:
    st.subheader("Metode pembayaran")
    pay = R[["Cash", "E-Money", "Voucher", "Gift"]].sum().reset_index()
    pay.columns = ["Metode", "Nilai"]
    fig = px.pie(pay, names="Metode", values="Nilai", hole=0.55)
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, width="stretch")

# ---------- pareto ----------
a, b = st.columns([2, 1])
agg = B.groupby("Barang", as_index=False)[["Qty", "Omzet", "Margin"]].sum()
agg = agg[agg["Omzet"] > 0].sort_values("Omzet", ascending=False).reset_index(drop=True)
agg["Kumulatif %"] = agg["Omzet"].cumsum() / agg["Omzet"].sum() * 100
awal = agg["Kumulatif %"] - agg["Omzet"] / agg["Omzet"].sum() * 100
agg["Kelas"] = awal.apply(lambda x: "A" if x < 80 else ("B" if x < 95 else "C"))
agg["Margin %"] = agg["Margin"] / agg["Omzet"] * 100

with a:
    st.subheader("Pareto barang")
    n = st.slider("Tampilkan top N barang", 10, 60, 25)
    top = agg.head(n)
    fig = go.Figure()
    fig.add_bar(x=top["Barang"], y=top["Omzet"], name="Omzet")
    fig.add_scatter(x=top["Barang"], y=top["Kumulatif %"], name="Kumulatif %", yaxis="y2", mode="lines+markers")
    fig.update_layout(
        height=420,
        margin=dict(l=0, r=0, t=10, b=0),
        yaxis2=dict(overlaying="y", side="right", range=[0, 100], ticksuffix="%"),
        legend=dict(orientation="h"),
    )
    st.plotly_chart(fig, width="stretch")
with b:
    st.subheader("Perbandingan per bulan")
    fig = go.Figure()
    fig.add_bar(x=ringkasan["Bulan"], y=ringkasan["Total"], name="Penjualan")
    fig.add_bar(x=ringkasan["Bulan"], y=ringkasan["Margin"], name="Margin")
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), barmode="group", legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")

# ---------- tabel ----------
nA = (agg["Kelas"] == "A").sum()
st.subheader("Daftar barang & kelas Pareto")
st.caption(f"{nA} dari {len(agg)} barang ({nA / len(agg) * 100:.0f}%) menyumbang ±80% omzet (kelas A)")
cari = st.text_input("Cari nama barang")
tabel = agg[agg["Barang"].str.contains(cari, case=False, na=False)] if cari else agg
st.dataframe(
    tabel,
    width="stretch",
    hide_index=True,
    column_config={
        "Qty": st.column_config.NumberColumn(format="%d"),
        "Omzet": st.column_config.NumberColumn(format="Rp %d"),
        "Margin": st.column_config.NumberColumn(format="Rp %d"),
        "Margin %": st.column_config.NumberColumn(format="%.1f%%"),
        "Kumulatif %": st.column_config.NumberColumn(format="%.1f%%"),
    },
)

with st.expander("Sumber data (sheet & kolom yang dipakai)"):
    st.markdown(
        """
- **Total per bulan (Penjualan)** → kartu KPI & metode bayar: `Total, HPP, Margin, Struk, Cash, E-Money, Voucher, Gift, Jumlah Item, QTY`
- **Penjualan Ags-Nov** → tren harian: `Bulan, Total, Margin, Struk` (tanggal Okt–Nov di file asli terbalik, jadi dibuat dari urutan baris)
- **Pareto Ags-Nov** → Pareto & tabel: `Nama Barang, Qty, Penjualan, Margin Rp, Bulan`
- Angka Okt–Nov bertipe teks/salah baca dibersihkan otomatis; hasil Pareto bisa selisih ±1% dari sheet ringkasan.
"""
    )
