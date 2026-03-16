import httpx
import os
from dotenv import load_dotenv

load_dotenv()

headers = {
    "Authorization": f"Bearer {os.getenv('CF_API_TOKEN')}",
    "Content-Type": "application/json"
}

# 升级表结构：增加 user_email 字段
sql = """
ALTER TABLE thoughts ADD COLUMN user_email TEXT;
"""

url = f"https://api.cloudflare.com/client/v4/accounts/{os.getenv('CF_ACCOUNT_ID')}/d1/database/{os.getenv('CF_DATABASE_ID')}/query"

try:
    r = httpx.post(url, headers=headers, json={"sql": sql}, timeout=30.0)
    result = r.json()
    if result.get("success"):
        print("Successfully added 'user_email' column to D1!")
    else:
        # 如果字段已存在会报错，这里忽略它
        print(f"Notice: {result.get('errors')[0].get('message')}")
except Exception as e:
    print(f"Error: {e}")
