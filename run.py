#!/usr/bin/env python3
"""
Cross-platform launcher for Library Management System
Works on Linux, Windows, and macOS
"""

import os
import sys
import platform
import subprocess

def check_dependencies():
    """Check and install required dependencies"""
    required_packages = [
        'bcrypt',
        'pillow',  # For barcode generation if needed
        # Tkinter is built into Python
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    return missing

def install_packages(packages):
    """Install missing packages using pip"""
    print(f"Installing missing packages: {', '.join(packages)}")
    
    for package in packages:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✓ Installed {package}")
        except subprocess.CalledProcessError:
            print(f"✗ Failed to install {package}")
            return False
    
    return True

def main():
    """Main launcher function"""
    print("=" * 60)
    print("Système de Gestion de Bibliothèque")
    print(f"Plateforme: {platform.system()} {platform.release()}")
    print("=" * 60)
    
    # Check dependencies
    missing = check_dependencies()
    
    if missing:
        print(f"\nPackages manquants: {', '.join(missing)}")
        response = input("Voulez-vous les installer? (o/n): ")
        if response.lower() in ['o', 'oui', 'y', 'yes']:
            if not install_packages(missing):
                print("Échec de l'installation des dépendances.")
                input("Appuyez sur Entrée pour quitter...")
                return
        else:
            print("Les packages requis sont nécessaires.")
            input("Appuyez sur Entrée pour quitter...")
            return
    
    # Create necessary directories
    os.makedirs('data', exist_ok=True)
    
    # Launch the application
    print("\nLancement de l'application...")
    try:
        from app.gui import main as gui_main
        gui_main()
    except Exception as e:
        print(f"Erreur lors du lancement: {e}")
        input("Appuyez sur Entrée pour quitter...")

if __name__ == "__main__":
    main()