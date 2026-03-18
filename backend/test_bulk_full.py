import asyncio
import httpx
import json

async def test_download():
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as client:
        resp = await client.post("/auth/login", json={"email": "demo@example.com", "password": "demo123"})
        token = resp.json()["access_token"]
        
        resp2 = await client.get("/uploads/bulk/template", headers={"Authorization": f"Bearer {token}"})
        print(f"Download status: {resp2.status_code}")
        print("Full error response:")
        print(resp2.text)

if __name__ == "__main__":
    asyncio.run(test_download())
