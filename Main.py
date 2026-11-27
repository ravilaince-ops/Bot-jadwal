import os, time, requests
from datetime import datetime, timedelta, timezone, date
from google import genai
from google.genai import types

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881036002044"

WATCHLIST = ["BBCA", "BBRI", "BMRI", "TLKM", "ADRO"]
MATA_UANG = ["USD", "GBP", "EUR", "JPY"]
MODELS = ["gemini-3-flash-preview", "gemini-3-pro-preview", "gemini-3.8-flash"]

# Instrumen yang dianalisa: (nama, simbol Yahoo)
PANTAU = [("BTC", "BTC-USD"), ("GBPUSD", "GBPUSD=X"),
          ("USD/IDR", "IDR=X"), ("IHSG", "^JKSE")] + \
         [(k, f"{k}.JK") for k in WATCHLIST]

UA = {"User-Agent": "Mozilla/5.0"}
WIB = timezone(timedelta(hours=7))
sekarang = datetime.now(WIB)
wib = sekarang.strftime("%d/%m %H:%M WIB")


def rp(x):
    return f"{x:,.0f}".replace(",", ".")


def angka(x, desimal=0):
    return rp(x) if desimal == 0 else f"{x:.{desimal}f}"


def panah(p):
    return "🟢" if p >= 0 else "🔴"


def pilih_mode():
    m = os.environ.get("MODE", "").strip()
    if m in ("jam", "kalender", "ticker", "berita", "tips"):
        return m
    mnt = sekarang.minute
    if mnt < 10:
        return "jam"
    if 30 <= mnt < 40:
        return "kalender"
    return {1: "ticker", 2: "berita", 4: "tips", 5: "ticker"}[mnt // 10]


# ---------- sumber data ----------
def yahoo(simbol):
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


def candle(simbol):
    """Harga penutupan per 1 jam, ~1 bulan terakhir."""
    try:
        r = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{simbol}",
            headers=UA, params={"interval": "1h", "range": "1mo"}, timeout=15)
        q = r.json()["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        return [c for c in q if c is not None]
    except Exception as e:
        print(f"Candle gagal {simbol}: {e}")
        return []


def rsi(closes, n=14):
    """RSI metode Wilder."""
    if len(closes) < n + 1:
        return None
    gain = loss = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        gain += max(d, 0)
        loss += max(-d, 0)
    gain /= n
    loss /= n
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        gain = (gain * (n - 1) + max(d, 0)) / n
        loss = (loss * (n - 1) + max(-d, 0)) / n
    if loss == 0:
        return 100.0
    return 100 - 100 / (1 + gain / loss)


def zona(r):
    if r is None:
        return "n/a"
    if r >= 70:
        return "JENUH BELI"
    if r <= 30:
        return "JENUH JUAL"
    return "netral"


def kumpulkan():
    """Harga, % harian, RSI, dan tren (vs rata-rata 20 candle) tiap instrumen."""
    hasil = {}
    for nama, simbol in PANTAU:
        h = yahoo(simbol)
        if not h:
            hasil[nama] = None
            continue
        c = candle(simbol)
        sma = sum(c[-20:]) / 20 if len(c) >= 20 else None
        tren = ("di atas rata-rata 20 candle" if sma and h[0] >= sma
                else "di bawah rata-rata 20 candle" if sma else "tren n/a")
        hasil[nama] = {"harga": h[0], "persen": h[1],
                       "rsi": rsi(c), "tren": tren}
    return hasil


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


def gemini(prompt, cari=True):
    client = genai.Client(
        api_key=KEY_GEMINI, http_options=types.HttpOptions(timeout=60000))
    config = (types.GenerateContentConfig(
        tools=[types.Tool(google_search=types.GoogleSearch())]) if cari else None)
    for m in MODELS:
        for i in range(2):
            try:
                t = client.models.generate_content(
                    model=m, contents=prompt, config=config).text.strip()
                return None if "TIDAK_DITEMUKAN" in t else t
            except Exception as e:
                print(f"Gemini gagal {m} ({i + 1}): {e}")
                time.sleep(5)
    return None


# ---------- potongan baris ----------
def baris_btc():
    b = btc()
    if not b:
        return "₿ BTC: gagal diambil"
    usd, idr, ch = b
    return f"₿ BTC: ${rp(usd)} (Rp{rp(idr)}) {panah(ch)} {ch:+.2f}%"


def baris_kurs():
    k = yahoo("IDR=X")
    return (f"💵 USD/IDR: Rp{rp(k[0])} {panah(k[1])} {k[1]:+.2f}%" if k
            else "💵 USD/IDR: gagal diambil")


def baris_ihsg():
    i = yahoo("^JKSE")
    return (f"📈 IHSG: {rp(i[0])} {panah(i[1])} {i[1]:+.2f}%" if i
            else "📈 IHSG: gagal diambil")


def baris_antam():
    a = gemini(
        "Cari harga emas Antam 1 gram hari ini dari situs Logam Mulia "
        "(logammulia.com) atau berita hari ini. Jawab SATU baris saja, "
        "format: 'Rp<harga jual>/gram (buyback Rp<harga buyback>)'. "
        "Kalau tidak yakin atau tidak ketemu, jawab persis: TIDAK_DITEMUKAN")
    return (f"🥇 Antam: {a}" if a
            else "🥇 Antam: gagal diambil, cek logammulia.com")


# ---------- mode pesan ----------
def analisa_ai(d):
    baris_data = []
    for nama, x in d.items():
        if not x:
            continue
        r = x["rsi"]
        rsi_txt = f"RSI(14,1 jam) {r:.0f} [{zona(r)}]" if r is not None else "RSI n/a"
        baris_data.append(
            f"{nama}: harga {x['harga']:.6g}, harian {x['persen']:+.2f}%, "
            f"{rsi_txt}, {x['tren']}")
    if not baris_data:
        return None
    prompt = (
        "Kamu analis pasar. Pakai HANYA data di bawah, jangan mengarang angka, "
        "berita, atau penyebab. RSI di atas 70 = jenuh beli, di bawah 30 = jenuh jual. "
        "Tulis maksimal 9 baris, gaya gaul, pakai emoji, dengan susunan:\n"
        "1) 'Suasana pasar:' ringkasan maks 2 kalimat.\n"
        "2) 'Sinyal:' 3 instrumen paling menarik, tiap satu baris format "
        "'NAMA — Bullish/Bearish/Netral: alasan maks 12 kata'.\n"
        "3) 'Waspada:' 1 risiko dari data.\n"
        "Ini analisis teknikal sederhana, bukan saran investasi.\n\nDATA:\n"
        + "\n".join(baris_data))
    return gemini(prompt, cari=False)


def pesan_jam():
    d = kumpulkan()

    def tampil(nama, awalan="", desimal=0):
        x = d.get(nama)
        if not x:
            return "gagal diambil"
        return (f"{awalan}{angka(x['harga'], desimal)} "
                f"{panah(x['persen'])} {x['persen']:+.2f}%")

    baris = [f"⏰ UPDATE {wib}", "", baris_btc(),
             f"💵 USD/IDR: {tampil('USD/IDR', 'Rp')}",
             f"💷 GBP/USD: {tampil('GBPUSD', '', 4)}",
             baris_antam(), "", f"📈 IHSG: {tampil('IHSG')}"]
    for kode in WATCHLIST:
        baris.append(f"• {kode}: {tampil(kode, 'Rp')}")

    ekstrem = [f"{n} RSI {x['rsi']:.0f} ({zona(x['rsi'])})"
               for n, x in d.items()
               if x and x["rsi"] is not None and zona(x["rsi"]) != "netral"]
    baris += ["", "🚨 Zona RSI: " +
              ("; ".join(ekstrem) if ekstrem else "semua netral (30-70)")]

    analisa = analisa_ai(d)
    baris += ["", "🧠 ANALISA AI",
              analisa if analisa else "gagal dibuat kali ini"]
    baris += ["", "ℹ️ Data & analisa otomatis, bisa tertunda/keliru. Bukan saran investasi."]
    return "\n".join(baris)


def bagian_kalender():
    baris = ["📅 Agenda rilis hari ini (WIB):"]
    try:
        r = requests.get(
            "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
            headers=UA, timeout=20)
        acara = []
        for e in r.json():
            if e.get("country") not in MATA_UANG:
                continue
            if e.get("impact") not in ("High", "Medium"):
                continue
            t = datetime.fromisoformat(e["date"]).astimezone(WIB)
            if t.date() == sekarang.date() and t >= sekarang - timedelta(minutes=30):
                acara.append((t, e))
        acara.sort(key=lambda x: x[0])
        if not acara:
            baris.append("Tidak ada rilis penting tersisa hari ini.")
        for t, e in acara[:8]:
            ikon = "🔴" if e["impact"] == "High" else "🟠"
            info = []
            if e.get("forecast"):
                info.append(f"perk. {e['forecast']}")
            if e.get("previous"):
                info.append(f"sblm. {e['previous']}")
            tambah = f" ({', '.join(info)})" if info else ""
            baris.append(f"{ikon} {t:%H:%M} {e['country']} {e['title']}{tambah}")
    except Exception as ex:
        print(f"Kalender gagal: {ex}")
        baris.append("gagal diambil")
    return "\n".join(baris)


def bagian_bunga():
    t = gemini(
        "Cari: (1) BI-Rate terbaru, (2) target suku bunga Fed Funds terbaru, "
        "(3) tanggal rapat BI dan The Fed berikutnya. Jawab 2 baris pendek: "
        "'BI Rate: x% (rapat berikut: tanggal)' dan 'Fed: x-y% (rapat berikut: tanggal)'. "
        "Kalau tidak yakin, jawab persis: TIDAK_DITEMUKAN")
    return "🏦 Suku bunga:\n" + (t if t else "gagal diambil, cek bi.go.id")


def bagian_libur():
    try:
        daftar = []
        for th in (sekarang.year, sekarang.year + 1):
            r = requests.get(
                f"https://date.nager.at/api/v3/PublicHolidays/{th}/ID", timeout=15)
            if r.status_code == 200:
                daftar += [(date.fromisoformat(h["date"]), h["localName"])
                           for h in r.json()]
        hari_ini = sekarang.date()
        depan = sorted([(d, n) for d, n in daftar if d >= hari_ini])
        baris = ["🗓️ Hari libur:"]
        if depan and depan[0][0] == hari_ini:
            baris.append(f"🎉 Hari ini libur: {depan[0][1]}")
            depan = depan[1:]
        for d, n in depan[:2]:
            baris.append(f"• {d:%d/%m/%Y} {n} ({(d - hari_ini).days} hari lagi)")
        return "\n".join(baris)
    except Exception as e:
        print(f"Libur gagal: {e}")
        return "🗓️ Hari libur: gagal diambil"


def pesan_kalender():
    return "\n\n".join([f"📊 EKONOMI {wib}", bagian_kalender(), bagian_bunga(),
                        bagian_libur()])


def pesan_ticker():
    return "\n".join([f"⚡ CEK CEPAT {wib}", "", baris_btc(), baris_kurs(),
                      baris_ihsg()])


def pesan_berita():
    t = gemini(
        "Cari 3 berita terpenting Indonesia dan ekonomi dalam 1-2 jam terakhir. "
        "Format 3 baris bernomor, maksimal 15 kata per baris, gaya gaul, pakai emoji. "
        "Kalau tidak ketemu, jawab persis: TIDAK_DITEMUKAN")
    return f"📰 BERITA {wib}\n\n" + (t if t else "Belum ada berita baru yang ketemu.")


def pesan_tips():
    t = gemini(
        f"Tulis 1 tips singkat (maks 2 kalimat) tentang manajemen risiko trading, "
        f"kebiasaan menabung, atau psikologi investor. Gaya gaul, pakai emoji. "
        f"Variasikan topik (seed {sekarang.day}-{sekarang.hour}).", cari=False)
    return f"💡 TIPS {wib}\n\n" + (t if t else "Disiplin > emosi. Jangan FOMO! 😎")


MODE = pilih_mode()
print("Mode:", MODE)
pesan = {"jam": pesan_jam, "kalender": pesan_kalender, "ticker": pesan_ticker,
         "berita": pesan_berita, "tips": pesan_tips}[MODE]()
print(pesan)

requests.post(
    "https://api.fonnte.com/send",
    headers={"Authorization": TOKEN_FONNTE},
    data={"target": NOMOR_LU, "message": pesan},
)
print("Udah kekirim!")
