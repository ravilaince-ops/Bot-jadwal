import os, time, requests
from google import genai
from google.genai import types

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881027377325"

client = genai.Client(api_key=KEY_GEMINI)

prompt = ("Cari harga emas Antam hari ini, harga USD ke Rupiah, dan 3 berita "
          "terpenting Indonesia hari ini. Bikin ringkasan max 10 baris, "
          "gaya gaul, pake emoji, siap kirim WA.")

config = types.GenerateContentConfig(
    tools=[types.Tool(google_search=types.GoogleSearch())]  # biar data real
)

MODELS = ["gemini-3-flash-preview", "gemini-3-pro-preview", "gemini-3.8-flash"]

hasil = None
for m in MODELS:
    for percobaan in range(3):
        try:
            hasil = client.models.generate_content(
                model=m, contents=prompt, config=config).text
            break
        except Exception as e:
            print(f"Gagal {m} (percobaan {percobaan+1}): {e}")
            time.sleep(5 * (percobaan + 1))  # 5, 10, 15 detik
    if hasil:
        break

if not hasil:
    hasil = "⚠️ Laporan pagi gagal dibuat (server AI sibuk). Coba cek manual ya."

requests.post("https://api.fonnte.com/send",
    headers={"Authorization": TOKEN_FONNTE},
    data={"target": NOMOR_LU, "message": f"☀️ LAPORAN PAGI BOS!\n\n{hasil}"})
print("Udah kekirim!")
