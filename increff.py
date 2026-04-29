# =========================
# 📦 INSTALL (run once)
# =========================
!pip install gspread google-auth pandas requests

# =========================
# 📥 IMPORTS
# =========================
import requests
import pandas as pd
import time
import gspread
from google.oauth2.service_account import Credentials
from google.colab import files

# =========================
# 🔑 UPLOAD CREDENTIALS
# =========================
print("Upload credentials.json")
uploaded = files.upload()

# =========================
# ⚙️ CONFIG
# =========================

BASE_URL = "https://rocketcommerce.omni.increff.com"

HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    "content-type": "application/json",
    "origin": BASE_URL,
    "referer": BASE_URL + "/ui/reporting/",
    "user-agent": "Mozilla/5.0",

    # 🔥 UPDATE DAILY
    "cookie": "SESSION=YOUR_SESSION; authToken=YOUR_TOKEN"
}

REPORT_ID = 107650

# Date dynamic
today = pd.Timestamp.now()
yesterday = today - pd.Timedelta(days=1)

DATE_FROM = yesterday.strftime("%Y-%m-%dT18:30:00.000Z")
DATE_TO = today.strftime("%Y-%m-%dT18:29:59.000Z")

# =========================
# 🚀 STEP 1: REQUEST REPORT
# =========================

session = requests.Session()
session.headers.update(HEADERS)

payload = {
    "paramMap": {
        "fulfillmentLocations": ["1100149292","1100149291"],
        "client": [
            "1101201582","1101207092","1101191016",
            "1101190335","1100014523","1100014520","1101207544"
        ],
        "dateFrom": [DATE_FROM],
        "dateTo": [DATE_TO],
        "status": ["GRN"]
    },
    "timezone": "Asia/Calcutta",
    "reportId": REPORT_ID,
    "fileFormat": "CSV"
}

print("🚀 Requesting report...")
res = session.post(BASE_URL + "/reporting/api/standard/app-access/request-report", json=payload)

if res.status_code != 200:
    print("❌ Error:", res.text)
    raise Exception("Request failed")

job_id = res.json()["jobId"]
print("✅ Job ID:", job_id)

# =========================
# ⏳ WAIT
# =========================
time.sleep(5)

# =========================
# 📥 STEP 2: GET DOWNLOAD URL
# =========================

res2 = session.get(f"{BASE_URL}/reporting/api/standard/request-report/{job_id}")

download_url = res2.text.strip().replace('"','')
print("📎 Got download URL")

# =========================
# 📥 STEP 3: DOWNLOAD CSV
# =========================

file = session.get(download_url)

with open("report.csv", "wb") as f:
    f.write(file.content)

print("✅ CSV Downloaded")

# =========================
# 📊 STEP 4: LOAD DATA
# =========================

df = pd.read_csv("report.csv")
print("📊 Data shape:", df.shape)
df.head()

# =========================
# ☁️ STEP 5: PUSH TO GOOGLE SHEETS
# =========================

scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

creds = Credentials.from_service_account_file(
    list(uploaded.keys())[0], scopes=scope
)

client = gspread.authorize(creds)

SHEET_ID = "YOUR_SHEET_ID"
sheet = client.open_by_key(SHEET_ID).sheet1

sheet.clear()
sheet.update([df.columns.values.tolist()] + df.values.tolist())

print("✅ Google Sheets updated!")
