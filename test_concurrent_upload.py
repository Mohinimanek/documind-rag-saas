import asyncio
import getpass
import httpx

BASE_URL = "http://127.0.0.1:8001"

async def main():
    email = input("Email: ")
    password = getpass.getpass("Password: ")

    async with httpx.AsyncClient() as client:
        login_response = await client.post(
            f"{BASE_URL}/auth/login",
            data={
                "username": email,
                "password": password
            }
        )

        print("Login:", login_response.status_code)

        if login_response.status_code != 200:
            print(login_response.text)
            return

        token = login_response.json()["access_token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        async def upload():
            with open("concurrent-test.pdf", "rb") as pdf:
                return await client.post(
                    f"{BASE_URL}/documents/upload",
                    headers=headers,
                    files={
                        "file": (
                            "concurrent-test.pdf",
                            pdf,
                            "application/pdf"
                        )
                    }
                )

        results = await asyncio.gather(
            upload(),
            upload(),
            return_exceptions=True
        )

        for index, result in enumerate(results, start=1):
            print(f"\nRequest {index}:")

            if isinstance(result, Exception):
                print("Error:", result)

            else:
                print("Status:", result.status_code)
                print("Response:", result.text)

if __name__ == "__main__":
    asyncio.run(main())