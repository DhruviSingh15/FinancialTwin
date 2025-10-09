#!/usr/bin/env python3
"""
Financial Twin - Status Check Script
This script checks if the application is running and all features are working.
"""

import requests
import json
import time
import sys

def check_application_status():
    """Check if the Financial Twin application is running properly"""
    base_url = "http://localhost:5000"
    
    print("🔍 Financial Twin - Status Check")
    print("=" * 50)
    
    # Check if server is running
    try:
        response = requests.get(f"{base_url}/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ Application Status: HEALTHY")
            print(f"📊 Database: {data['database']}")
            print(f"👥 Users: {data['stats']['users']}")
            print(f"💰 Transactions: {data['stats']['transactions']}")
            print(f"🎯 Goals: {data['stats']['goals']}")
            print(f"📋 Budgets: {data['stats']['budgets']}")
            
            print("\n🚀 Features Status:")
            for feature, status in data['features'].items():
                print(f"   {feature.title()}: {status}")
            
            return True
        else:
            print(f"❌ Application Status: ERROR (HTTP {response.status_code})")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Application Status: NOT RUNNING")
        print("💡 Make sure to start the application with: python app.py")
        return False
    except Exception as e:
        print(f"❌ Application Status: ERROR - {e}")
        return False

def check_web_pages():
    """Check if web pages are accessible"""
    base_url = "http://localhost:5000"
    
    print("\n🌐 Web Pages Check:")
    print("-" * 30)
    
    pages = [
        ("Home", "/"),
        ("Login", "/login"),
        ("Register", "/register"),
        ("Dashboard", "/dashboard"),
        ("Transactions", "/transactions"),
        ("Goals", "/goals"),
        ("Budgets", "/budgets"),
        ("Reports", "/reports")
    ]
    
    for name, path in pages:
        try:
            response = requests.get(f"{base_url}{path}", timeout=5)
            if response.status_code in [200, 302]:  # 302 is redirect (expected for protected pages)
                print(f"✅ {name}: Accessible")
            else:
                print(f"⚠️ {name}: HTTP {response.status_code}")
        except Exception as e:
            print(f"❌ {name}: Error - {e}")

def main():
    """Main function to run all checks"""
    print("Starting Financial Twin Status Check...")
    print()
    
    # Check application status
    app_healthy = check_application_status()
    
    if app_healthy:
        # Check web pages
        check_web_pages()
        
        print("\n" + "=" * 50)
        print("🎉 All checks completed!")
        print("\n📋 Next Steps:")
        print("1. Open http://localhost:5000 in your browser")
        print("2. Login with demo/demo123 or create a new account")
        print("3. Add transactions to see charts and reports")
        print("4. Explore all features: Dashboard, Reports, Goals, Budgets")
        print("5. Test AI Chat and Forecasting features")
    else:
        print("\n" + "=" * 50)
        print("❌ Application is not running properly")
        print("\n🔧 Troubleshooting:")
        print("1. Make sure you ran: python app.py")
        print("2. Check if port 5000 is available")
        print("3. Look for error messages in the terminal")
        print("4. Try restarting the application")
        
        sys.exit(1)

if __name__ == "__main__":
    main() 