#!/bin/bash

echo "🔧 Installation du Système de Gestion de Bibliothèque"
echo "======================================================"

# Check Python version
python3 --version
if [ $? -ne 0 ]; then
    echo "❌ Python 3 n'est pas installé"
    echo "Installez Python 3.8 ou supérieur:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "  macOS: brew install python3"
    exit 1
fi

# Create virtual environment
echo "📁 Création de l'environnement virtuel..."
python3 -m venv venv

# Activate virtual environment
echo "🔧 Activation de l'environnement..."
source venv/bin/activate

# Install dependencies
echo "📦 Installation des dépendances..."
pip install --upgrade pip
pip install -r requirements.txt

# Create necessary directories
echo "📂 Création des répertoires..."
mkdir -p data backups

# Make scripts executable
chmod +x run.py

echo ""
echo "✅ Installation terminée!"
echo ""
echo "Pour lancer l'application:"
echo "  source venv/bin/activate  # Activez l'environnement virtuel"
echo "  python run.py             # Lancez l'application"
echo ""
echo "OU utilisez directement:"
echo "  ./run.py"
echo ""
echo "📋 Identifiants par défaut:"
echo "  Admin: admin / admin123"
echo ""