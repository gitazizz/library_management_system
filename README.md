# Système de Gestion de Bibliothèque

## 📋 Description
Système complet de gestion de bibliothèque avec authentification, gestion des prêts, catalogue, et statistiques.

## 🚀 Installation

### Prérequis
- Python 3.8 ou supérieur
- pip (gestionnaire de packages Python)

### Installation sur Linux/macOS/Windows

1. **Cloner/Extraire le projet**
```bash
# Sur Linux/macOS
git clone [repository-url]
cd library_management_system

# Sur Windows
# Extraire l'archive ZIP et ouvrir le dossier dans l'invite de commande

Installer les dépendances

bash
pip install -r requirements.txt
Lancer l'application

bash
# Méthode 1: Utiliser le lanceur
python run.py

# Méthode 2: Lancer directement
python -m app.gui
👥 Utilisateurs par Défaut
Administrateur:

Login: admin

Mot de passe: admin123

Rôle: Admin complet

Créer un bibliothécaire:

Connectez-vous en tant qu'admin

Allez dans "Gestion Utilisateurs"

Ajoutez un nouvel utilisateur avec rôle "bibliothecaire"

📁 Structure du Projet
text
library_management_system/
├── app/              # Code source principal
├── data/             # Base de données SQLite
├── requirements.txt  # Dépendances Python
├── run.py           # Lanceur multiplateforme
└── README.md        # Documentation# library_management_system
