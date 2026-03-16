import httpx
import os
import json
from dotenv import load_dotenv

load_dotenv()

headers = {
    "Authorization": f"Bearer {os.getenv('CF_API_TOKEN')}",
    "Content-Type": "application/json"
}

sql = """
CREATE TABLE IF NOT EXISTS thoughts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day INTEGER,
    question TEXT,
    answer TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""

url = f"https://api.cloudflare.com/client/v4/accounts/{os.getenv('CF_ACCOUNT_ID')}/d1/database/{os.getenv('CF_DATABASE_ID')}/query"

try:
    r = httpx.post(url, headers=headers, json={"sql": sql}, timeout=30.0)
    result = r.json()
    if result.get("success"):
        print("Successfully created/verified 'thoughts' table in Cloudflare D1!")
    else:
        print(f"Failed: {result}")
except Exception as e:
    print(f"Error: {e}")
