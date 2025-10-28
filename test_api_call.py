import requests
import json

print("Testing registration endpoint...")
print("=" * 50)

url = "http://localhost:5000/api/auth/register"
data = {"username": "lakshay", "password": "test123"}

print(f"\nPOST {url}")
print(f"Data: {json.dumps(data, indent=2)}")

try:
    response = requests.post(url, json=data)
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"\nResponse Body:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
