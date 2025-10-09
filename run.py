#!/usr/bin/env python3
"""
Financial Twin - Startup Script
"""

import os
import sys

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app import app, db
    
    print("🚀 Starting Financial Twin Application...")
    print("📊 Database initialization...")
    
    with app.app_context():
        db.create_all()
        print("✅ Database tables created successfully")
    
    print("🌐 Application ready to run!")
    print("📝 To start the server, run: python app.py")
    print("🔗 The application will be available at: http://localhost:5000")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("💡 Make sure all dependencies are installed: pip install -r requirements.txt")
except Exception as e:
    print(f"❌ Error: {e}")
    print("💡 Check your configuration and try again") 