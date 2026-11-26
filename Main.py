import os, time, requests
from datetime import datetime, timedelta, timezone
from google import genai
from google.genai import types

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881027377325"

client = genai.Client(api_key=KEY_GEMINI)

wib = datetime.now(timezone(timedelta(hours=7))).strftime("%H:%M WIB")

prompt = (
    f"Sekarang jam {wib}. Cari harga emas Antam terbaru, kurs USD ke Rupiah, "
    "dan 1-2 berita Indonesia paling baru dalam 1 jam terakhir. "
    "Max 6 baris, gaya gaul, pake emoji, siap kirim WA."
)

config = types.GenerateContentConfig(
    tools=[types.Tool(google_search=types.GoogleSearch())]
)

MODELS = ["gemini-3-flash-preview", "gemini-3-pro-preview", "gemini-3.8-flash"]

hasil = None
for m in MODELS:
    for percobaan in range(3):
        try:
            hasil = client.models.generate_content(
                model=m, contents=prompt, config=config
            ).text
            break
        except Exception as e:
            print(f"Gagal {m} (percobaan {percobaan + 1}): {e}")
            time.sleep(5 * (percobaan + 1))
    if hasil:
        break

if not hasil:
    hasil = "⚠️ Update gagal dibuat (server AI sibuk). Coba cek manual ya."

requests.post(
    "https://api.fonnte.com/send",
    headers={"Authorization": TOKEN_FONNTE},
    data={"target": NOMOR_LU, "message": f"⏰ UPDATE {wib}\n\n{hasil}"},
)
print("Udah kekirim!")
