import requests
import json

BASE_URL = "http://localhost:8000"

# 1. Login to get token
# Assuming there is a user 'test@example.com' with password 'password123' 
# or I'll just check if I can get current user's email from DB
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
# I'll just use the first user
import sqlite3
conn = sqlite3.connect('networth.db')
cursor = conn.cursor()
cursor.execute("SELECT email FROM users LIMIT 1")
row = cursor.fetchone()
email = row[0] if row else "test@example.com"
conn.close()

print(f"Logging in as {email}")
resp = requests.post(f"{BASE_URL}/login", data={"username": email, "password": "password123"})
if resp.status_code != 200:
    print(f"Login failed: {resp.text}")
else:
    token = resp.json()["access_token"]
    print(f"Token: {token[:10]}...")
    
    # 2. Try bulk download
    resp = requests.get(f"{BASE_URL}/uploads/bulk/template", headers={"Authorization": f"Bearer {token}"})
    print(f"Download status: {resp.status_code}")
    if resp.status_code == 200:
        print("Download OK")
        with open("test_bulk.xlsx", "wb") as f:
            f.write(resp.content)
        print("Saved to test_bulk.xlsx")
    else:
        print(f"Download Failed: {resp.text}")
