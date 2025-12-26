import bcrypt
from app.database import Database

class AuthSystem:
    def __init__(self):
        self.db = Database()
        self.current_user = None
    
    def hash_password(self, password):
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    def check_password(self, password, hashed):
        return bcrypt.checkpw(password.encode('utf-8'), hashed)
    
    def login(self, username, password):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, login, password, role, nom, prenom, email FROM Utilisateurs WHERE login=?",
            (username,)
        )
        
        user = cursor.fetchone()
        conn.close()
        
        if user and self.check_password(password, user[2]):
            self.current_user = {
                'id': user[0],
                'username': user[1],
                'role': user[3],
                'nom': user[4],
                'prenom': user[5],
                'email': user[6]
            }
            return True, "Login successful"
        return False, "Invalid credentials"
    
    def register_user(self, user_data, role='lecteur'):
        """Register new user"""
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            
            # Check if username exists
            cursor.execute("SELECT id FROM Utilisateurs WHERE login=?", (user_data['login'],))
            if cursor.fetchone():
                return False, "Username already exists"
            
            # Check if email exists
            cursor.execute("SELECT id FROM Utilisateurs WHERE email=?", (user_data['email'],))
            if cursor.fetchone():
                return False, "Email already exists"
            
            # Hash password
            hashed_password = self.hash_password(user_data['password'])
            
            # Insert user
            cursor.execute('''
            INSERT INTO Utilisateurs (login, password, role, nom, prenom, email)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                user_data['login'],
                hashed_password,
                role,
                user_data['nom'],
                user_data['prenom'],
                user_data['email']
            ))
            
            user_id = cursor.lastrowid
            
            # If it's a reader, create adherent record
            if role == 'lecteur':
                cursor.execute('''
                INSERT INTO Adherents (user_id, adresse, telephone, date_inscription, cotisation)
                VALUES (?, ?, ?, date('now'), ?)
                ''', (
                    user_id,
                    user_data.get('adresse', ''),
                    user_data.get('telephone', ''),
                    0.0
                ))
            
            conn.commit()
            conn.close()
            return True, "User registered successfully"
            
        except Exception as e:
            return False, f"Registration failed: {str(e)}"
    
    def get_current_user(self):
        return self.current_user
    
    def logout(self):
        self.current_user = None
        return True