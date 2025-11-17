import google.generativeai as genai
import datetime
import requests
import subprocess
import os

# ============================
# CONFIG (via environment var)
# ============================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
FONNTE_TOKEN = os.getenv("FONNTE_TOKEN")
TARGET_PHONE = os.getenv("TARGET_PHONE")

if not GEMINI_API_KEY:
    raise ValueError("❌ GEMINI_API_KEY belum di-set")
if not FONNTE_TOKEN:
    raise ValueError("❌ FONNTE_TOKEN belum di-set")
if not TARGET_PHONE:
    raise ValueError("❌ TARGET_PHONE belum di-set")

genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel(model_name="gemini-1.5-flash")

# ============================
# GET SSH ATTEMPTS
# ============================
def get_ssh_attempts():
    try:
        # Ambil 20 percobaan login terakhir
        result = subprocess.check_output(
            "grep 'Failed password' /var/log/auth.log 2>/dev/null | tail -n 20",
            shell=True
        )
        log = result.decode()

        if not log.strip():
            return "Tidak ada percobaan login mencurigakan."

        return log

    except Exception as e:
        return f"⚠️ ERROR membaca auth.log: {e}"

# ============================
# AI ANALYSIS
# ============================
def get_gemini_analysis(log_text):
    try:
        prompt = (
            "Berikut adalah percobaan login SSH gagal di server:\n\n"
            f"{log_text}\n\n"
            "Berikan analisis singkat dan apa yang sebaiknya dilakukan. "
            "Gunakan bahasa yang ringkas."
        )

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"⚠️ Gagal mendapatkan analisis dari Gemini: {e}"

# ============================
# SEND WHATSAPP (FONNTE)
# ============================
def send_whatsapp(message):
    payload = {
        "target": TARGET_PHONE,
        "message": message
    }
    headers = {"Authorization": FONNTE_TOKEN}

    try:
        r = requests.post("https://api.fonnte.com/send", data=payload, headers=headers)
        return r.status_code
    except Exception as e:
        return f"⚠️ Fonnte error: {e}"

# ============================
# EXECUTION FLOW
# ============================
log = get_ssh_attempts()
ai_response = get_gemini_analysis(log)

full_message = (
    f"[{datetime.datetime.now()}] ⚠️ Percobaan Login Terdeteksi!\n\n"
    f"{log}\n\n🧠 Analisis Gemini:\n{ai_response}"
)

status = send_whatsapp(full_message)

print("=== MONITORING DONE ===")
print("WA Status:", status)
