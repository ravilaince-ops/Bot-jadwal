import os, requests
from google import genai

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881027377325"

client = genai.Client(api_key=KEY_GEMINI)

prompt = "Cari harga emas Antam hari ini, harga USD ke Rupiah, dan 3 berita terpenting Indonesia hari ini. Bikin ringkasan max 10 baris, gaya gaul, pake emoji, siap kirim WA."

hasil = None
for m in ["gemini-3-flash-preview", "gemini-3-pro-preview", "gemini-3.8-flash"]:
    try:
        hasil = client.models.generate_content(model=m, contents=prompt).text
        break
    except Exception as e:
        print(f"Gagal pake {m}: {e}")
        continue
requests.post("https://api.fonnte.com/send",
  headers={"Authorization": TOKEN_FONNTE},
  data={"target": NOMOR_LU, "message": f"☀️ LAPORAN PAGI BOS!\n\n{hasil}"})
print("Udah kekirim!")
