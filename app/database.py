import sqlite3
import os
from datetime import datetime, timedelta
import bcrypt

class Database:
    def __init__(self, db_path="data/library.db"):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def init_db(self):
        """Initialize database with all required tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create Users table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Utilisateurs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'bibliothecaire', 'lecteur')),
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        )
        ''')
        
        # Create Adherents table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Adherents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            adresse TEXT,
            telephone TEXT,
            date_inscription DATE NOT NULL,
            cotisation REAL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES Utilisateurs(id)
        )
        ''')
        
        # Create Ouvrages table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Ouvrages (
            isbn TEXT PRIMARY KEY,
            titre TEXT NOT NULL,
            auteur TEXT NOT NULL,
            editeur TEXT NOT NULL,
            annee INTEGER,
            categorie TEXT,
            disponible BOOLEAN DEFAULT 1
        )
        ''')
        
        # Create Exemplaires table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Exemplaires (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ouvrage_isbn TEXT NOT NULL,
            code_barre TEXT UNIQUE NOT NULL,
            etat TEXT DEFAULT 'bon',
            FOREIGN KEY (ouvrage_isbn) REFERENCES Ouvrages(isbn)
        )
        ''')
        
        # Create Emprunts table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Emprunts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exemplaire_id INTEGER NOT NULL,
            adherent_id INTEGER NOT NULL,
            date_emprunt DATE NOT NULL,
            date_retour_prevue DATE NOT NULL,
            date_retour_effective DATE,
            statut TEXT DEFAULT 'en_cours' CHECK(statut IN ('en_cours', 'retourne', 'en_retard')),
            FOREIGN KEY (exemplaire_id) REFERENCES Exemplaires(id),
            FOREIGN KEY (adherent_id) REFERENCES Adherents(id)
        )
        ''')
        
        # Create Reservations table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ouvrage_isbn TEXT NOT NULL,
            adherent_id INTEGER NOT NULL,
            date_reservation DATE NOT NULL,
            statut TEXT DEFAULT 'en_attente',
            FOREIGN KEY (ouvrage_isbn) REFERENCES Ouvrages(isbn),
            FOREIGN KEY (adherent_id) REFERENCES Adherents(id)
        )
        ''')
        
        # Create default admin user if not exists
        self.create_default_admin(cursor)
        
        conn.commit()
        conn.close()
    
    def create_default_admin(self, cursor):
        """Create default admin user"""
        cursor.execute("SELECT COUNT(*) FROM Utilisateurs WHERE role='admin'")
        if cursor.fetchone()[0] == 0:
            # Default admin credentials
            hashed_password = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt())
            cursor.execute('''
            INSERT INTO Utilisateurs (login, password, role, nom, prenom, email)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', ('admin', hashed_password, 'admin', 'Admin', 'System', 'admin@library.com'))
    
    def execute_query(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        result = cursor.fetchall()
        conn.commit()
        conn.close()
        return result