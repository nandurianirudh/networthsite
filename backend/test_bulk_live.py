import asyncio
import httpx

async def test_download():
    # First login
    async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
        # Get token
        resp = await client.post("/auth/login", json={"email": "demo@example.com", "password": "demo123"})
        print(f"Login status: {resp.status_code}")
        if resp.status_code != 200:
            print(f"Login error: {resp.text}")
            return
        token = resp.json()["access_token"]
        print(f"Got token: {token[:15]}...")
        
        # Test bulk download
        resp2 = await client.get("/uploads/bulk/template", headers={"Authorization": f"Bearer {token}"})
        print(f"Download status: {resp2.status_code}")
        if resp2.status_code == 200:
            print(f"SUCCESS! Content-Length: {len(resp2.content)} bytes")
            print(f"Content-Type: {resp2.headers.get('content-type')}")
        else:
            print(f"Error body: {resp2.text[:1000]}")

if __name__ == "__main__":
    asyncio.run(test_download())
