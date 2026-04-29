import requests
import pandas as pd
import time
import gspread
import os
import json
from google.oauth2.service_account import Credentials

# ---------------------------
# 🔑 CONFIG FROM SECRETS
# ---------------------------

BASE_URL = "https://rocketcommerce.omni.increff.com"

COOKIE = os.environ["COOKIE"]
SHEET_ID = os.environ["SHEET_ID"]
GOOGLE_CREDS = json.loads(os.environ["GOOGLE_CREDENTIALS"])

# ---------------------------
# 📡 HEADERS
# ---------------------------

HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    "content-type": "application/json",
    "origin": BASE_URL,
    "referer": BASE_URL + "/ui/reporting/",
    "user-agent": "Mozilla/5.0",
    "cookie": COOKIE
}

# ---------------------------
# 🔢 REPORT CONFIG
# ---------------------------

REPORT_ID = 107650

today = pd.Timestamp.now()
yesterday = today - pd.Timedelta(days=1)

DATE_FROM = yesterday.strftime("%Y-%m-%dT18:30:00.000Z")
DATE_TO = today.strftime("%Y-%m-%dT18:29:59.000Z")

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

# ---------------------------
# 🚀 STEP 1: REQUEST REPORT
# ---------------------------

session = requests.Session()
session.headers.update(HEADERS)

print("🚀 Requesting report...")

res = session.post(
    BASE_URL + "/reporting/api/standard/app-access/request-report",
    json=payload
)

if res.status_code != 200:
    print("❌ Step 1 failed:", res.text)
    raise Exception("Request failed")

job_id = res.json().get("jobId")
print("✅ Job ID:", job_id)

# ---------------------------
# ⏳ WAIT
# ---------------------------

time.sleep(5)

# ---------------------------
# 📥 STEP 2: GET DOWNLOAD URL
# ---------------------------

result_url = f"{BASE_URL}/reporting/api/standard/request-report/{job_id}"

res2 = session.get(result_url)

if res2.status_code != 200:
    print("❌ Step 2 failed:", res2.text)
    raise Exception("Fetch failed")

download_url = res2.text.strip().replace('"', '')

print("📎 Download URL obtained")

# ---------------------------
# 📥 STEP 3: DOWNLOAD CSV
# ---------------------------

file = session.get(download_url)

if file.status_code != 200:
    print("❌ File download failed:", file.text)
    raise Exception("Download failed")

file_name = "report.csv"

with open(file_name, "wb") as f:
    f.write(file.content)

print("✅ CSV downloaded")

# ---------------------------
# 📊 STEP 4: LOAD DATA
# ---------------------------

df = pd.read_csv(file_name)

print("📊 Data shape:", df.shape)

# ---------------------------
# ☁️ STEP 5: PUSH TO GOOGLE SHEETS
# ---------------------------

scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

creds = Credentials.from_service_account_info(
    GOOGLE_CREDS, scopes=scope
)

client = gspread.authorize(creds)

sheet = client.open_by_key(SHEET_ID).sheet1

sheet.clear()
sheet.update([df.columns.values.tolist()] + df.values.tolist())

print("✅ Google Sheets updated!")

# ---------------------------
# 🎉 DONE
# ---------------------------

print("🎯 Pipeline completed successfully!")
