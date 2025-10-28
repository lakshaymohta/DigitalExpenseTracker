import requests
import json

BASE_URL = "http://localhost:5000/api"

print("=" * 60)
print("Testing Expense Tracker API")
print("=" * 60)

# Test 1: Health Check
print("\n1. Testing Health Check...")
response = requests.get(f"{BASE_URL}/health")
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")

# Test 2: Register User
print("\n2. Testing User Registration...")
register_data = {
    "username": "testuser",
    "password": "test1234"
}
response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
print(f"Status: {response.status_code}")
result = response.json()
print(f"Response: {json.dumps(result, indent=2)}")

if response.status_code == 201:
    TOKEN = result['token']
    print(f"\n✅ Token received: {TOKEN[:50]}...")
else:
    print("\n❌ Registration failed")
    exit()

# Test 3: Login User
print("\n3. Testing User Login...")
login_data = {
    "username": "testuser",
    "password": "test1234"
}
response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 4: Get Current User
print("\n4. Testing Get Current User...")
headers = {"Authorization": f"Bearer {TOKEN}"}
response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 5: Add Transaction
print("\n5. Testing Add Transaction...")
transaction_data = {
    "description": "Test expense from Zomato",
    "amount": 450.50,
    "date": "2025-10-23",
    "category": "Food"
}
response = requests.post(f"{BASE_URL}/transactions", 
                        json=transaction_data, 
                        headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 6: Parse SMS
print("\n6. Testing SMS Parsing...")
sms_data = {
    "sms": "Sent Rs.1001.60 From To DISTRICT MOVIE TICKET On 15/09/25"
}
response = requests.post(f"{BASE_URL}/transactions/parse-sms",
                        json=sms_data,
                        headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 7: Get Transactions
print("\n7. Testing Get Transactions...")
response = requests.get(f"{BASE_URL}/transactions", headers=headers)
print(f"Status: {response.status_code}")
transactions = response.json()
print(f"Found {len(transactions.get('transactions', []))} transactions")
print(f"Response: {json.dumps(transactions, indent=2)}")

# Test 8: Dashboard Summary
print("\n8. Testing Dashboard Summary...")
response = requests.get(f"{BASE_URL}/dashboard/summary", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 9: Last 7 Days
print("\n9. Testing Last 7 Days...")
response = requests.get(f"{BASE_URL}/dashboard/last-7-days", headers=headers)
print(f"Status: {response.status_code}")
result = response.json()
print(f"Days data: {len(result.get('days', []))} days")
print(f"Response: {json.dumps(result, indent=2)}")

# Test 10: Monthly Trend
print("\n10. Testing Monthly Trend...")
response = requests.get(f"{BASE_URL}/dashboard/monthly-trend", headers=headers)
print(f"Status: {response.status_code}")
result = response.json()
print(f"Months data: {len(result.get('months', []))} months")
print(f"Response: {json.dumps(result, indent=2)}")

# Test 11: Top Categories
print("\n11. Testing Top Categories...")
response = requests.get(f"{BASE_URL}/dashboard/top-categories", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 12: Month Comparison
print("\n12. Testing Month Comparison...")
response = requests.get(f"{BASE_URL}/charts/month-comparison", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test 13: Category Breakdown
print("\n13. Testing Category Breakdown...")
response = requests.get(f"{BASE_URL}/charts/category-breakdown", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

print("\n" + "=" * 60)
print("✅ All Tests Complete!")
print("=" * 60)
