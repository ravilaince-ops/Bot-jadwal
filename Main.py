import os, requests
from google import genai

TOKEN_FONNTE = os.environ["TOKEN_FONNTE"]
KEY_GEMINI = os.environ["GEMINI_KEY"]
NOMOR_LU = "62881027377325"

client = genai.Client(api_key=KEY_GEMINI)

prompt = "Cari harga emas Antam hari ini, harga USD ke Rupiah, dan 3 berita terpenting Indonesia hari ini. Bikin ringkasan max 10 baris, gaya gaul, pake emoji, siap kirim WA."

hasil = client.models.generate_content(model="gemini-3.8-flash", contents=prompt).text
print(hasil)

requests.post("https://api.fonnte.com/send",
  headers={"Authorization": TOKEN_FONNTE},
  data={"6288994251464": NOMOR_LU, "message": f"☀️ LAPORAN PAGI BOS!\n\n{hasil}"})
print("Udah kekirim!")
