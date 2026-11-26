import os, time, requests
from datetime import datetime, timedelta, timezone
from google import genai
from google.genai import types

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881027377325"

# Daftar saham yang dipantau (ganti sesuka kamu, kode BEI)
WATCHLIST = ["BBCA", "BBRI", "BMRI", "TLKM", "ADRO"]

UA = {"User-Agent": "Mozilla/5.0"}
wib = datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m %H:%M WIB")


def rp(x):
    return f"{x:,.0f}".replace(",", ".")


def panah(p):
    return "🟢" if p >= 0 else "🔴"


def yahoo(simbol):
    """Harga terakhir + % perubahan harian dari Yahoo Finance."""
    try:
        r = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{simbol}",
            headers=UA, params={"interval": "1d", "range": "1d"}, timeout=15)
        m = r.json()["chart"]["result"][0]["meta"]
        harga = m["regularMarketPrice"]
        prev = m.get("chartPreviousClose")
        persen = (harga - prev) / prev * 100 if prev else 0
        return harga, persen
    except Exception as e:
        print(f"Yahoo gagal {simbol}: {e}")
        return None


def btc():
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "bitcoin", "vs_currencies": "usd,idr",
                    "include_24hr_change": "true"}, timeout=15)
        d = r.json()["bitcoin"]
        return d["usd"], d["idr"], d["usd_24h_change"]
    except Exception as e:
        print(f"CoinGecko gagal: {e}")
        return None


def antam():
    """Harga emas Antam lewat Gemini + Google Search."""
    client = genai.Client(
        api_key=KEY_GEMINI,
        http_options=types.HttpOptions(timeout=60000))
    config = types.GenerateContentConfig(
        tools=[types.Tool(google_search=types.GoogleSearch())])
    prompt = (
        "Cari harga emas Antam 1 gram hari ini dari situs Logam Mulia "
        "(logammulia.com) atau berita hari ini. Jawab SATU baris saja, "
        "format: 'Rp<harga jual>/gram (buyback Rp<harga buyback>)'. "
        "Kalau tidak yakin atau tidak ketemu, jawab persis: TIDAK_DITEMUKAN")
    for m in ["gemini-3-flash-preview", "gemini-3-pro-preview", "gemini-3.8-flash"]:
        for i in range(2):
            try:
                t = client.models.generate_content(
                    model=m, contents=prompt, config=config).text.strip()
                return None if "TIDAK_DITEMUKAN" in t else t
            except Exception as e:
                print(f"Gemini gagal {m} ({i + 1}): {e}")
                time.sleep(5)
    return None


baris = [f"⏰ UPDATE {wib}", ""]

# BITCOIN
b = btc()
if b:
    usd, idr, ch = b
    baris.append(f"₿ BTC: ${rp(usd)} (Rp{rp(idr)}) {panah(ch)} {ch:+.2f}%")
else:
    baris.append("₿ BTC: gagal diambil")

# USD/IDR
k = yahoo("IDR=X")
baris.append(f"💵 USD/IDR: Rp{rp(k[0])} {panah(k[1])} {k[1]:+.2f}%" if k
             else "💵 USD/IDR: gagal diambil")

# EMAS ANTAM
a = antam()
baris.append(f"🥇 Antam: {a}" if a
             else "🥇 Antam: gagal diambil, cek logammulia.com")

# IHSG
i = yahoo("^JKSE")
baris.append("")
baris.append(f"📈 IHSG: {rp(i[0])} {panah(i[1])} {i[1]:+.2f}%" if i
             else "📈 IHSG: gagal diambil")

# SAHAM WATCHLIST
for kode in WATCHLIST:
    s = yahoo(f"{kode}.JK")
    if s:
        baris.append(f"• {kode}: Rp{rp(s[0])} {panah(s[1])} {s[1]:+.2f}%")
    else:
        baris.append(f"• {kode}: gagal diambil")

baris.append("")
baris.append("ℹ️ Data otomatis, bisa tertunda. Bukan saran investasi.")

pesan = "\n".join(baris)
print(pesan)

requests.post(
    "https://api.fonnte.com/send",
    headers={"Authorization": TOKEN_FONNTE},
    data={"target": NOMOR_LU, "message": pesan},
)
print("Udah kekirim!")
