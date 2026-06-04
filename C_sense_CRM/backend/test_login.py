#!/usr/bin/env python3
"""
Test login functionality
"""
import requests
import json

def test_login():
    """Test the login endpoint"""
    
    url = "http://localhost:8000/api/auth/login"
    
    # Test admin login
    admin_data = {
        "email": "admin@csense.ai",
        "password": "admin123"
    }
    
    print("🧪 Testing Admin Login...")
    print(f"URL: {url}")
    print(f"Data: {admin_data}")
    
    try:
        response = requests.post(url, json=admin_data)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Admin Login Successful!")
            print(f"Token Type: {result.get('token_type')}")
            print(f"Access Token (first 50 chars): {result.get('access_token', '')[:50]}...")
        else:
            print("❌ Admin Login Failed!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()
    
    # Test customer login
    customer_data = {
        "email": "customer@test.com",
        "password": "customer123"
    }
    
    print("🧪 Testing Customer Login...")
    print(f"Data: {customer_data}")
    
    try:
        response = requests.post(url, json=customer_data)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Customer Login Successful!")
            print(f"Token Type: {result.get('token_type')}")
            print(f"Access Token (first 50 chars): {result.get('access_token', '')[:50]}...")
        else:
            print("❌ Customer Login Failed!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_cors():
    """Test CORS headers"""
    print("\n🧪 Testing CORS Configuration...")
    
    try:
        # Test OPTIONS request (preflight)
        response = requests.options("http://localhost:8000/api/auth/login")
        print(f"OPTIONS Status Code: {response.status_code}")
        
        # Check CORS headers
        cors_headers = [
            'Access-Control-Allow-Origin',
            'Access-Control-Allow-Methods',
            'Access-Control-Allow-Headers',
            'Access-Control-Allow-Credentials'
        ]
        
        print("CORS Headers:")
        for header in cors_headers:
            value = response.headers.get(header)
            print(f"  {header}: {value}")
            
    except Exception as e:
        print(f"❌ CORS Test Error: {e}")

if __name__ == "__main__":
    print("🚀 Testing Csense CRM Login...")
    print("=" * 50)
    
    test_login()
    test_cors()
    
    print("\n" + "=" * 50)
    print("✅ Login testing completed!")
    print("\n📌 Credentials for testing:")
    print("Admin: admin@csense.ai / admin123")
    print("Customer: customer@test.com / customer123")
    print("\n🌐 Frontend: http://localhost:3001")
    print("📚 API Docs: http://localhost:8000/docs")
