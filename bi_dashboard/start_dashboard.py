#!/usr/bin/env python3
"""
BI Dashboard Startup Script
Simple script to start the dashboard with proper configuration
"""
import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_virtual_environment():
    """Check if virtual environment is activated."""
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment is activated")
        return True
    else:
        print("⚠️  Virtual environment not detected")
        print("It's recommended to use a virtual environment")
        return True  # Continue anyway

def install_dependencies():
    """Install required dependencies."""
    requirements_file = Path(__file__).parent / "backend" / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    print("📦 Installing dependencies...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def check_database_connection():
    """Test database connection."""
    try:
        # Add backend directory to path
        backend_path = Path(__file__).parent / "backend"
        sys.path.insert(0, str(backend_path))
        
        from database import test_connection
        if test_connection():
            print("✅ Database connection successful")
            return True
        else:
            print("❌ Database connection failed")
            print("Please check your SQL Server configuration in backend/config.py")
            return False
    except ImportError as e:
        print(f"❌ Failed to import database module: {e}")
        return False
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def check_excel_file():
    """Check if Excel file is accessible."""
    try:
        # Add backend directory to path
        backend_path = Path(__file__).parent / "backend"
        sys.path.insert(0, str(backend_path))
        
        from config import config
        excel_path = config.get_excel_path()
        
        if os.path.exists(excel_path):
            print("✅ Excel file found")
            return True
        else:
            print(f"⚠️  Excel file not found: {excel_path}")
            print("Please update the path in backend/config.py or ensure the file exists")
            return True  # Continue anyway, Excel is optional
    except Exception as e:
        print(f"⚠️  Excel file check failed: {e}")
        return True  # Continue anyway

def start_server():
    """Start the FastAPI server."""
    backend_path = Path(__file__).parent / "backend"
    main_file = backend_path / "main.py"
    
    if not main_file.exists():
        print("❌ main.py not found in backend directory")
        return False
    
    print("🚀 Starting BI Dashboard server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("🔄 Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        # Change to backend directory
        os.chdir(backend_path)
        
        # Start the server
        subprocess.run([sys.executable, "main.py"])
        return True
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        return True
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False

def main():
    """Main startup function."""
    print("🎯 BI Dashboard Startup")
    print("=" * 50)
    
    # Check system requirements
    if not check_python_version():
        return 1
    
    check_virtual_environment()
    
    # Install dependencies
    if not install_dependencies():
        return 1
    
    # Check connections
    if not check_database_connection():
        print("\n⚠️  Database connection failed, but continuing...")
        print("Some features may not work properly.")
    
    check_excel_file()
    
    print("\n" + "=" * 50)
    print("🎉 All checks completed!")
    print("=" * 50)
    
    # Start server
    if not start_server():
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())