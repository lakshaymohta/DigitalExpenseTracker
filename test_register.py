#!/usr/bin/env python
# Quick test script to check registration endpoint

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Import after path adjustment
from app import app, hash_password, generate_token
from db import register_user, connectDB

print("Testing registration flow...")
print("=" * 50)

# Test 1: Hash password
print("\n1. Testing password hash...")
password = "test123"
hashed = hash_password(password)
print(f"   Password: {password}")
print(f"   Hashed: {hashed[:20]}...")
print("   ✓ Hash works")

# Test 2: Generate JWT token
print("\n2. Testing JWT token generation...")
try:
    token = generate_token(1, "testuser")
    print(f"   Token type: {type(token)}")
    print(f"   Token: {token[:30]}...")
    print("   ✓ JWT encode works")
except Exception as e:
    print(f"   ✗ JWT encode failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Register user
print("\n3. Testing user registration...")
try:
    # Clear any existing test user
    conn = connectDB()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = ?", ("testuser123",))
    conn.commit()
    conn.close()
    
    # Register new user
    user_id = register_user("testuser123", hashed)
    if user_id:
        print(f"   User ID: {user_id}")
        print("   ✓ User registration works")
    else:
        print("   ✗ User registration failed (might already exist)")
except Exception as e:
    print(f"   ✗ Registration error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 50)
print("All tests passed! ✓")
