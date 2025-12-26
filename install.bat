@echo off
echo 🔧 Installation du Système de Gestion de Bibliothèque
echo ======================================================

:: Check Python
python --version
if errorlevel 1 (
    echo ❌ Python n'est pas installé ou n'est pas dans le PATH
    echo Téléchargez Python depuis https://python.org
    pause
    exit /b 1
)

:: Create virtual environment
echo 📁 Création de l'environnement virtuel...
python -m venv venv

:: Activate virtual environment
echo 🔧 Activation de l'environnement...
call venv\Scripts\activate.bat

:: Install dependencies
echo 📦 Installation des dépendances...
pip install --upgrade pip
pip install -r requirements.txt

:: Create necessary directories
echo 📂 Création des répertoires...
if not exist data mkdir data
if not exist backups mkdir backups

echo.
echo ✅ Installation terminée!
echo.
echo Pour lancer l'application:
echo   venv\Scripts\activate  ^> Activez l'environnement virtuel
echo   python run.py          ^> Lancez l'application
echo.
echo 📋 Identifiants par défaut:
echo   Admin: admin / admin123
echo.
pause