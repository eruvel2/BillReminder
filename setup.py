"""Quick setup script to help configure the Bill Reminder System."""
import os
import sys
import subprocess

def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")

def check_python_version():
    """Check if Python version is 3.9+."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9 or higher is required")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")
    return True

def check_postgres():
    """Check if PostgreSQL is accessible."""
    try:
        result = subprocess.run(
            ['psql', '--version'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"✓ PostgreSQL: {result.stdout.strip()}")
            return True
    except FileNotFoundError:
        pass
    
    print("❌ PostgreSQL not found in PATH")
    print("   Please install PostgreSQL and add it to your PATH")
    return False

def check_file_exists(filepath, description):
    """Check if a file exists."""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"❌ {description} not found: {filepath}")
        return False

def create_env_file():
    """Create .env file from template if it doesn't exist."""
    if os.path.exists('.env'):
        print("✓ .env file already exists")
        return True
    
    if os.path.exists('.env.example'):
        try:
            with open('.env.example', 'r') as src:
                content = src.read()
            with open('.env', 'w') as dst:
                dst.write(content)
            print("✓ Created .env file from template")
            print("   ⚠️  Please edit .env and add your credentials")
            return True
        except Exception as e:
            print(f"❌ Error creating .env file: {e}")
            return False
    else:
        print("❌ .env.example not found")
        return False

def install_dependencies():
    """Install Python dependencies."""
    print("\nInstalling Python dependencies...")
    try:
        subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
            check=True
        )
        print("✓ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False

def main():
    """Run setup checks."""
    print_header("Bill Reminder System - Setup Check")
    
    all_good = True
    
    # Check Python version
    if not check_python_version():
        all_good = False
    
    # Check PostgreSQL
    if not check_postgres():
        all_good = False
    
    # Check for required files
    check_file_exists('requirements.txt', 'Requirements file')
    check_file_exists('.env.example', 'Environment template')
    
    # Create .env if needed
    create_env_file()
    
    # Check for Google credentials
    if not check_file_exists('credentials.json', 'Google OAuth credentials'):
        print("   Download from: https://console.cloud.google.com/")
        all_good = False
    
    # Offer to install dependencies
    if all_good:
        print("\n" + "-" * 60)
        response = input("\nInstall Python dependencies now? (y/n): ")
        if response.lower() == 'y':
            install_dependencies()
    
    # Print next steps
    print_header("Next Steps")
    
    print("1. Configure .env file with your credentials:")
    print("   - Google OAuth credentials")
    print("   - Google AI API key (for Gemini)")
    print("   - PostgreSQL connection details")
    print("   - QuickBooks company file path")
    print()
    print("2. Download Google OAuth credentials:")
    print("   - Go to https://console.cloud.google.com/")
    print("   - Enable Gmail API and Google Calendar API")
    print("   - Create OAuth 2.0 credentials")
    print("   - Download as credentials.json")
    print()
    print("3. Create PostgreSQL database:")
    print("   psql -U postgres -c \"CREATE DATABASE bill_reminder;\"")
    print()
    print("4. Initialize the application:")
    print("   python main.py init")
    print()
    print("5. Run your first scan:")
    print("   python main.py scan")
    print()
    
    if all_good:
        print("✓ Setup check passed!")
    else:
        print("⚠️  Please resolve the issues above before proceeding")

if __name__ == '__main__':
    main()
