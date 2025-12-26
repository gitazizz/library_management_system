import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkinter import filedialog
import sqlite3
from app.database import Database
from datetime import datetime, timedelta
import csv
import json

class AdminPanel:
    def __init__(self, root, auth):
        self.root = root
        self.auth = auth
        self.db = Database()
        self.user = auth.get_current_user()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup admin interface"""
        self.clear_window()
        
        # Title bar
        title_frame = tk.Frame(self.root, bg="#2c3e50", height=60)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)
        
        ttk.Label(title_frame, text=f"Administration - {self.user['prenom']} {self.user['nom']}",
                 style='Title.TLabel', foreground='white', background="#2c3e50").pack(side='left', padx=20)
        
        # Logout button
        logout_btn = ttk.Button(title_frame, text="Déconnexion", 
                               command=self.logout)
        logout_btn.pack(side='right', padx=20)
        
        # Main container with notebook (tabs)
        main_container = tk.Frame(self.root)
        main_container.pack(expand=True, fill='both', padx=10, pady=10)
        
        notebook = ttk.Notebook(main_container)
        notebook.pack(expand=True, fill='both')
        
        # Create tabs
        self.create_users_tab(notebook)
        self.create_books_tab(notebook)
        self.create_loans_tab(notebook)
        self.create_statistics_tab(notebook)
        self.create_system_tab(notebook)
    
    def create_users_tab(self, notebook):
        """Create user management tab"""
        users_frame = ttk.Frame(notebook)
        notebook.add(users_frame, text="👥 Utilisateurs")
        
        # Top buttons frame
        btn_frame = ttk.Frame(users_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Ajouter Utilisateur", 
                  command=self.add_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Modifier", 
                  command=self.edit_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Supprimer", 
                  command=self.delete_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_users).pack(side='left', padx=5)
        
        # Search frame
        search_frame = ttk.Frame(users_frame)
        search_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(search_frame, text="Rechercher:").pack(side='left', padx=5)
        self.user_search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.user_search_var, width=30)
        search_entry.pack(side='left', padx=5)
        ttk.Button(search_frame, text="Rechercher", 
                  command=self.search_users).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_users())
        
        # Users treeview
        tree_frame = ttk.Frame(users_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ID', 'Login', 'Nom', 'Prénom', 'Email', 'Rôle', 'Inscription', 'Cotisation')
        self.users_tree = ttk.Treeview(tree_frame, columns=columns, 
                                      show='headings', 
                                      yscrollcommand=v_scroll.set,
                                      xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [50, 100, 100, 100, 150, 100, 100, 80]
        for col, width in zip(columns, col_widths):
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=width, minwidth=50)
        
        self.users_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.users_tree.yview)
        h_scroll.config(command=self.users_tree.xview)
        
        # Load users
        self.refresh_users()
    
    def refresh_users(self):
        """Refresh users list"""
        # Clear tree
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        # Query users with adherent info
        query = """
        SELECT u.id, u.login, u.nom, u.prenom, u.email, u.role, 
               a.date_inscription, a.cotisation
        FROM Utilisateurs u
        LEFT JOIN Adherents a ON u.id = a.user_id
        ORDER BY u.id
        """
        
        users = self.db.execute_query(query)
        
        for user in users:
            # Format date
            inscription = user[6] if user[6] else 'N/A'
            cotisation = f"{user[7]:.2f} €" if user[7] is not None else '0.00 €'
            
            self.users_tree.insert('', 'end', values=(
                user[0], user[1], user[2], user[3], user[4], user[5],
                inscription, cotisation
            ))
    
    def add_user(self):
        """Add new user dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Ajouter Utilisateur")
        dialog.geometry("400x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Variables
        role_var = tk.StringVar(value='lecteur')
        
        # Form fields
        ttk.Label(dialog, text="Rôle:").pack(padx=20, pady=(20, 5))
        role_combo = ttk.Combobox(dialog, textvariable=role_var, 
                                 values=['admin', 'bibliothecaire', 'lecteur'],
                                 state='readonly')
        role_combo.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Login:").pack(padx=20, pady=5)
        login_entry = ttk.Entry(dialog, width=30)
        login_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Mot de passe:").pack(padx=20, pady=5)
        password_entry = ttk.Entry(dialog, width=30, show="*")
        password_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Nom:").pack(padx=20, pady=5)
        nom_entry = ttk.Entry(dialog, width=30)
        nom_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Prénom:").pack(padx=20, pady=5)
        prenom_entry = ttk.Entry(dialog, width=30)
        prenom_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Email:").pack(padx=20, pady=5)
        email_entry = ttk.Entry(dialog, width=30)
        email_entry.pack(padx=20, pady=(0, 10))
        
        # Additional fields for adherents
        ttk.Label(dialog, text="Adresse:").pack(padx=20, pady=5)
        adresse_entry = ttk.Entry(dialog, width=30)
        adresse_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Téléphone:").pack(padx=20, pady=5)
        telephone_entry = ttk.Entry(dialog, width=30)
        telephone_entry.pack(padx=20, pady=(0, 10))
        
        def save_user():
            """Save new user"""
            user_data = {
                'login': login_entry.get(),
                'password': password_entry.get(),
                'nom': nom_entry.get(),
                'prenom': prenom_entry.get(),
                'email': email_entry.get(),
                'adresse': adresse_entry.get(),
                'telephone': telephone_entry.get()
            }
            
            # Validate
            if not all([user_data['login'], user_data['password'], 
                       user_data['nom'], user_data['prenom'], user_data['email']]):
                messagebox.showerror("Erreur", "Tous les champs obligatoires doivent être remplis")
                return
            
            # Create user using auth system
            success, msg = self.auth.register_user(user_data, role_var.get())
            
            if success:
                messagebox.showinfo("Succès", msg)
                self.refresh_users()
                dialog.destroy()
            else:
                messagebox.showerror("Erreur", msg)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Enregistrer", command=save_user).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
        
        login_entry.focus()
    
    def edit_user(self):
        """Edit selected user"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un utilisateur")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        
        # Get user details
        query = """
        SELECT u.login, u.nom, u.prenom, u.email, u.role, 
               a.adresse, a.telephone, a.cotisation
        FROM Utilisateurs u
        LEFT JOIN Adherents a ON u.id = a.user_id
        WHERE u.id = ?
        """
        
        user = self.db.execute_query(query, (user_id,))[0]
        
        # Edit dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Modifier Utilisateur")
        dialog.geometry("400x450")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Form fields
        ttk.Label(dialog, text="Login:").pack(padx=20, pady=(20, 5))
        login_var = tk.StringVar(value=user[0])
        login_entry = ttk.Entry(dialog, textvariable=login_var, width=30, state='readonly')
        login_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Nouveau mot de passe (laisser vide pour ne pas changer):").pack(padx=20, pady=5)
        password_entry = ttk.Entry(dialog, width=30, show="*")
        password_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Nom:").pack(padx=20, pady=5)
        nom_var = tk.StringVar(value=user[1])
        nom_entry = ttk.Entry(dialog, textvariable=nom_var, width=30)
        nom_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Prénom:").pack(padx=20, pady=5)
        prenom_var = tk.StringVar(value=user[2])
        prenom_entry = ttk.Entry(dialog, textvariable=prenom_var, width=30)
        prenom_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Email:").pack(padx=20, pady=5)
        email_var = tk.StringVar(value=user[3])
        email_entry = ttk.Entry(dialog, textvariable=email_var, width=30)
        email_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Adresse:").pack(padx=20, pady=5)
        adresse_var = tk.StringVar(value=user[5] if user[5] else '')
        adresse_entry = ttk.Entry(dialog, textvariable=adresse_var, width=30)
        adresse_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Téléphone:").pack(padx=20, pady=5)
        telephone_var = tk.StringVar(value=user[6] if user[6] else '')
        telephone_entry = ttk.Entry(dialog, textvariable=telephone_var, width=30)
        telephone_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(dialog, text="Cotisation:").pack(padx=20, pady=5)
        cotisation_var = tk.StringVar(value=str(user[7] if user[7] else 0.0))
        cotisation_entry = ttk.Entry(dialog, textvariable=cotisation_var, width=30)
        cotisation_entry.pack(padx=20, pady=(0, 20))
        
        def update_user():
            """Update user in database"""
            try:
                conn = self.db.get_connection()
                cursor = conn.cursor()
                
                # Update user
                update_query = """
                UPDATE Utilisateurs 
                SET nom = ?, prenom = ?, email = ?
                WHERE id = ?
                """
                cursor.execute(update_query, (nom_var.get(), prenom_var.get(), 
                                            email_var.get(), user_id))
                
                # Update password if provided
                if password_entry.get():
                    from auth import AuthSystem
                    auth = AuthSystem()
                    hashed = auth.hash_password(password_entry.get())
                    cursor.execute("UPDATE Utilisateurs SET password = ? WHERE id = ?",
                                 (hashed, user_id))
                
                # Update adherent info if exists
                cursor.execute("SELECT id FROM Adherents WHERE user_id = ?", (user_id,))
                adherent = cursor.fetchone()
                
                if adherent:
                    update_adherent = """
                    UPDATE Adherents 
                    SET adresse = ?, telephone = ?, cotisation = ?
                    WHERE user_id = ?
                    """
                    cursor.execute(update_adherent, (
                        adresse_var.get(), telephone_var.get(),
                        float(cotisation_var.get() or 0), user_id
                    ))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Utilisateur mis à jour")
                self.refresh_users()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la mise à jour: {str(e)}")
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="Enregistrer", command=update_user).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
    
    def delete_user(self):
        """Delete selected user"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un utilisateur")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        user_login = self.users_tree.item(selection[0])['values'][1]
        
        if messagebox.askyesno("Confirmation", 
                              f"Voulez-vous vraiment supprimer l'utilisateur '{user_login}'?\nCette action est irréversible."):
            try:
                # Check if user has active loans
                query = "SELECT COUNT(*) FROM Emprunts WHERE adherent_id = ? AND statut = 'en_cours'"
                active_loans = self.db.execute_query(query, (user_id,))[0][0]
                
                if active_loans > 0:
                    messagebox.showerror("Erreur", 
                                        f"L'utilisateur a {active_loans} prêt(s) en cours.\nVeuillez les retourner avant de supprimer.")
                    return
                
                # Delete user
                self.db.execute_query("DELETE FROM Adherents WHERE user_id = ?", (user_id,))
                self.db.execute_query("DELETE FROM Utilisateurs WHERE id = ?", (user_id,))
                
                messagebox.showinfo("Succès", "Utilisateur supprimé")
                self.refresh_users()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def search_users(self):
        """Search users by criteria"""
        search_term = self.user_search_var.get().strip()
        
        if not search_term:
            self.refresh_users()
            return
        
        # Clear tree
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        # Search query
        query = """
        SELECT u.id, u.login, u.nom, u.prenom, u.email, u.role, 
               a.date_inscription, a.cotisation
        FROM Utilisateurs u
        LEFT JOIN Adherents a ON u.id = a.user_id
        WHERE u.login LIKE ? OR u.nom LIKE ? OR u.prenom LIKE ? 
              OR u.email LIKE ? OR u.role LIKE ?
        ORDER BY u.id
        """
        
        search_pattern = f"%{search_term}%"
        users = self.db.execute_query(query, (search_pattern, search_pattern, 
                                             search_pattern, search_pattern, search_pattern))
        
        for user in users:
            inscription = user[6] if user[6] else 'N/A'
            cotisation = f"{user[7]:.2f} €" if user[7] is not None else '0.00 €'
            
            self.users_tree.insert('', 'end', values=(
                user[0], user[1], user[2], user[3], user[4], user[5],
                inscription, cotisation
            ))
    
    def create_books_tab(self, notebook):
        """Create book management tab"""
        books_frame = ttk.Frame(notebook)
        notebook.add(books_frame, text="📚 Catalogue")
        
        # Top buttons frame
        btn_frame = ttk.Frame(books_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Ajouter Ouvrage", 
                  command=self.add_book).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Ajouter Exemplaire", 
                  command=self.add_exemplar).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Modifier", 
                  command=self.edit_book).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Supprimer", 
                  command=self.delete_book).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_books).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Exporter CSV", 
                  command=self.export_books_csv).pack(side='left', padx=5)
        
        # Search frame
        search_frame = ttk.Frame(books_frame)
        search_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(search_frame, text="Rechercher par:").pack(side='left', padx=5)
        
        self.book_search_type = tk.StringVar(value='titre')
        search_combo = ttk.Combobox(search_frame, textvariable=self.book_search_type,
                                   values=['titre', 'auteur', 'isbn', 'categorie', 'editeur'],
                                   width=15, state='readonly')
        search_combo.pack(side='left', padx=5)
        
        self.book_search_term = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.book_search_term, width=30)
        search_entry.pack(side='left', padx=5)
        ttk.Button(search_frame, text="Rechercher", 
                  command=self.search_books).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_books())
        
        # Books treeview
        tree_frame = ttk.Frame(books_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ISBN', 'Titre', 'Auteur', 'Éditeur', 'Année', 'Catégorie', 
                  'Disponible', 'Exemplaires')
        self.books_tree = ttk.Treeview(tree_frame, columns=columns, 
                                      show='headings', 
                                      yscrollcommand=v_scroll.set,
                                      xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [120, 200, 150, 150, 80, 100, 100, 100]
        for col, width in zip(columns, col_widths):
            self.books_tree.heading(col, text=col)
            self.books_tree.column(col, width=width, minwidth=50)
        
        self.books_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.books_tree.yview)
        h_scroll.config(command=self.books_tree.xview)
        
        # Load books
        self.refresh_books()
    
    def refresh_books(self):
        """Refresh books list"""
        # Clear tree
        for item in self.books_tree.get_children():
            self.books_tree.delete(item)
        
        # Query books with exemplar count
        query = """
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(e.id) as exemplaire_count
        FROM Ouvrages o
        LEFT JOIN Exemplaires e ON o.isbn = e.ouvrage_isbn
        GROUP BY o.isbn
        ORDER BY o.titre
        """
        
        books = self.db.execute_query(query)
        
        for book in books:
            disponible = "Oui" if book[6] else "Non"
            self.books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7]
            ))
    
    def add_book(self):
        """Add new book dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Ajouter Nouvel Ouvrage")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Form fields
        fields = [
            ("ISBN*:", "isbn"),
            ("Titre*:", "titre"),
            ("Auteur*:", "auteur"),
            ("Éditeur*:", "editeur"),
            ("Année:", "annee"),
            ("Catégorie:", "categorie")
        ]
        
        entries = {}
        
        for i, (label, key) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=i, column=0, padx=20, pady=10, sticky='w')
            entries[key] = ttk.Entry(dialog, width=40)
            entries[key].grid(row=i, column=1, padx=20, pady=10, sticky='ew')
        
        # Disponible checkbox
        disponible_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(dialog, text="Disponible immédiatement", 
                       variable=disponible_var).grid(row=len(fields), column=1, 
                                                    padx=20, pady=10, sticky='w')
        
        def save_book():
            """Save new book"""
            # Validate required fields
            required = ['isbn', 'titre', 'auteur', 'editeur']
            for field in required:
                if not entries[field].get().strip():
                    messagebox.showerror("Erreur", f"Le champ {field} est obligatoire")
                    return
            
            # Check if ISBN already exists
            check_query = "SELECT COUNT(*) FROM Ouvrages WHERE isbn = ?"
            exists = self.db.execute_query(check_query, (entries['isbn'].get(),))[0][0]
            
            if exists > 0:
                messagebox.showerror("Erreur", "Cet ISBN existe déjà")
                return
            
            # Insert book
            insert_query = """
            INSERT INTO Ouvrages (isbn, titre, auteur, editeur, annee, categorie, disponible)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            
            try:
                annee = entries['annee'].get() if entries['annee'].get().isdigit() else None
                categorie = entries['categorie'].get() if entries['categorie'].get() else 'Général'
                
                self.db.execute_query(insert_query, (
                    entries['isbn'].get(),
                    entries['titre'].get(),
                    entries['auteur'].get(),
                    entries['editeur'].get(),
                    annee,
                    categorie,
                    1 if disponible_var.get() else 0
                ))
                
                messagebox.showinfo("Succès", "Ouvrage ajouté avec succès")
                self.refresh_books()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'ajout: {str(e)}")
        
        # Buttons frame
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=len(fields)+1, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Enregistrer", command=save_book).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
        
        # Configure grid weights
        dialog.grid_columnconfigure(1, weight=1)
        
        entries['isbn'].focus()
    
    def add_exemplar(self):
        """Add new exemplar to existing book"""
        selection = self.books_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un ouvrage")
            return
        
        isbn = self.books_tree.item(selection[0])['values'][0]
        titre = self.books_tree.item(selection[0])['values'][1]
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Ajouter Exemplaire - {titre}")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text=f"ISBN: {isbn}", font=('Arial', 10, 'bold')).pack(pady=10)
        ttk.Label(dialog, text=f"Titre: {titre}").pack(pady=5)
        
        ttk.Label(dialog, text="Code-barres*:").pack(pady=(20, 5))
        code_var = tk.StringVar()
        code_entry = ttk.Entry(dialog, textvariable=code_var, width=30)
        code_entry.pack(pady=(0, 10))
        
        ttk.Label(dialog, text="État:").pack(pady=5)
        etat_var = tk.StringVar(value='bon')
        etat_combo = ttk.Combobox(dialog, textvariable=etat_var,
                                 values=['bon', 'moyen', 'mauvais', 'neuf'],
                                 state='readonly', width=20)
        etat_combo.pack(pady=(0, 20))
        
        def save_exemplar():
            """Save new exemplar"""
            code = code_var.get().strip()
            
            if not code:
                messagebox.showerror("Erreur", "Le code-barres est obligatoire")
                return
            
            # Check if code already exists
            check_query = "SELECT COUNT(*) FROM Exemplaires WHERE code_barre = ?"
            exists = self.db.execute_query(check_query, (code,))[0][0]
            
            if exists > 0:
                messagebox.showerror("Erreur", "Ce code-barres existe déjà")
                return
            
            # Insert exemplar
            insert_query = """
            INSERT INTO Exemplaires (ouvrage_isbn, code_barre, etat)
            VALUES (?, ?, ?)
            """
            
            try:
                self.db.execute_query(insert_query, (isbn, code, etat_var.get()))
                
                # Update book availability if it was marked as unavailable
                update_query = "UPDATE Ouvrages SET disponible = 1 WHERE isbn = ? AND disponible = 0"
                self.db.execute_query(update_query, (isbn,))
                
                messagebox.showinfo("Succès", "Exemplaire ajouté avec succès")
                self.refresh_books()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'ajout: {str(e)}")
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Enregistrer", command=save_exemplar).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
        
        code_entry.focus()
    
    def edit_book(self):
        """Edit selected book"""
        selection = self.books_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un ouvrage")
            return
        
        isbn = self.books_tree.item(selection[0])['values'][0]
        
        # Get book details
        query = "SELECT * FROM Ouvrages WHERE isbn = ?"
        book = self.db.execute_query(query, (isbn,))[0]
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Modifier Ouvrage")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Form fields
        fields = [
            ("ISBN:", "isbn", book[0], True),  # Read-only
            ("Titre*:", "titre", book[1], False),
            ("Auteur*:", "auteur", book[2], False),
            ("Éditeur*:", "editeur", book[3], False),
            ("Année:", "annee", book[4], False),
            ("Catégorie:", "categorie", book[5], False)
        ]
        
        entries = {}
        
        for i, (label, key, value, readonly) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=i, column=0, padx=20, pady=10, sticky='w')
            
            state = 'readonly' if readonly else 'normal'
            entries[key] = ttk.Entry(dialog, width=40, state=state)
            
            if value:
                entries[key].insert(0, str(value))
            
            entries[key].grid(row=i, column=1, padx=20, pady=10, sticky='ew')
        
        # Disponible checkbox
        disponible_var = tk.BooleanVar(value=bool(book[6]))
        ttk.Checkbutton(dialog, text="Disponible", 
                       variable=disponible_var).grid(row=len(fields), column=1, 
                                                    padx=20, pady=10, sticky='w')
        
        def update_book():
            """Update book in database"""
            # Validate required fields
            required = ['titre', 'auteur', 'editeur']
            for field in required:
                if not entries[field].get().strip():
                    messagebox.showerror("Erreur", f"Le champ {field} est obligatoire")
                    return
            
            # Update book
            update_query = """
            UPDATE Ouvrages 
            SET titre = ?, auteur = ?, editeur = ?, annee = ?, categorie = ?, disponible = ?
            WHERE isbn = ?
            """
            
            try:
                annee = entries['annee'].get() if entries['annee'].get().isdigit() else None
                categorie = entries['categorie'].get() if entries['categorie'].get() else 'Général'
                
                self.db.execute_query(update_query, (
                    entries['titre'].get(),
                    entries['auteur'].get(),
                    entries['editeur'].get(),
                    annee,
                    categorie,
                    1 if disponible_var.get() else 0,
                    isbn
                ))
                
                messagebox.showinfo("Succès", "Ouvrage mis à jour")
                self.refresh_books()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la mise à jour: {str(e)}")
        
        # Buttons frame
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=len(fields)+1, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Enregistrer", command=update_book).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
        
        # Configure grid weights
        dialog.grid_columnconfigure(1, weight=1)
        
        entries['titre'].focus()
    
    def delete_book(self):
        """Delete selected book"""
        selection = self.books_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un ouvrage")
            return
        
        isbn = self.books_tree.item(selection[0])['values'][0]
        titre = self.books_tree.item(selection[0])['values'][1]
        
        # Check if book has exemplars
        query = "SELECT COUNT(*) FROM Exemplaires WHERE ouvrage_isbn = ?"
        exemplar_count = self.db.execute_query(query, (isbn,))[0][0]
        
        # Check if book has active loans
        loan_query = """
        SELECT COUNT(*) FROM Emprunts e
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        WHERE ex.ouvrage_isbn = ? AND e.statut = 'en_cours'
        """
        active_loans = self.db.execute_query(loan_query, (isbn,))[0][0]
        
        message_text = f"Voulez-vous vraiment supprimer '{titre}'?\n"
        message_text += f"Exemplaires: {exemplar_count}\n"
        
        if active_loans > 0:
            message_text += f"PRÊTS ACTIFS: {active_loans}\nCette action n'est pas recommandée!"
        
        if messagebox.askyesno("Confirmation", message_text):
            try:
                # Delete exemplars first (cascade would be better with foreign keys)
                self.db.execute_query("DELETE FROM Exemplaires WHERE ouvrage_isbn = ?", (isbn,))
                
                # Delete book
                self.db.execute_query("DELETE FROM Ouvrages WHERE isbn = ?", (isbn,))
                
                messagebox.showinfo("Succès", "Ouvrage supprimé")
                self.refresh_books()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def search_books(self):
        """Search books by criteria"""
        search_term = self.book_search_term.get().strip()
        search_type = self.book_search_type.get()
        
        if not search_term:
            self.refresh_books()
            return
        
        # Clear tree
        for item in self.books_tree.get_children():
            self.books_tree.delete(item)
        
        # Build search query based on type
        if search_type == 'titre':
            where_clause = "o.titre LIKE ?"
        elif search_type == 'auteur':
            where_clause = "o.auteur LIKE ?"
        elif search_type == 'isbn':
            where_clause = "o.isbn LIKE ?"
        elif search_type == 'categorie':
            where_clause = "o.categorie LIKE ?"
        elif search_type == 'editeur':
            where_clause = "o.editeur LIKE ?"
        else:
            where_clause = "o.titre LIKE ?"
        
        query = f"""
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(e.id) as exemplaire_count
        FROM Ouvrages o
        LEFT JOIN Exemplaires e ON o.isbn = e.ouvrage_isbn
        WHERE {where_clause}
        GROUP BY o.isbn
        ORDER BY o.titre
        """
        
        search_pattern = f"%{search_term}%"
        books = self.db.execute_query(query, (search_pattern,))
        
        for book in books:
            disponible = "Oui" if book[6] else "Non"
            self.books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7]
            ))
    
    def export_books_csv(self):
        """Export books to CSV file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Exporter le catalogue"
        )
        
        if not file_path:
            return
        
        try:
            # Get all books
            query = """
            SELECT isbn, titre, auteur, editeur, annee, categorie, disponible
            FROM Ouvrages
            ORDER BY titre
            """
            books = self.db.execute_query(query)
            
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile, delimiter=';')
                
                # Write header
                writer.writerow(['ISBN', 'Titre', 'Auteur', 'Éditeur', 
                                'Année', 'Catégorie', 'Disponible'])
                
                # Write data
                for book in books:
                    disponible = "Oui" if book[6] else "Non"
                    writer.writerow([
                        book[0], book[1], book[2], book[3],
                        book[4] if book[4] else '',
                        book[5] if book[5] else '',
                        disponible
                    ])
            
            messagebox.showinfo("Succès", f"Catalogue exporté vers:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'export: {str(e)}")
    
    def create_loans_tab(self, notebook):
        """Create loan management tab"""
        loans_frame = ttk.Frame(notebook)
        notebook.add(loans_frame, text="📋 Prêts")
        
        # Top buttons frame
        btn_frame = ttk.Frame(loans_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Nouveau Prêt", 
                  command=self.new_loan).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Enregistrer Retour", 
                  command=self.return_loan).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Voir Pénalités", 
                  command=self.show_penalties).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_loans).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Exporter", 
                  command=self.export_loans).pack(side='left', padx=5)
        
        # Filter frame
        filter_frame = ttk.Frame(loans_frame)
        filter_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Filtrer par:").pack(side='left', padx=5)
        
        self.loan_filter = tk.StringVar(value='tous')
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.loan_filter,
                                   values=['tous', 'en_cours', 'en_retard', 'retourne'],
                                   width=15, state='readonly')
        filter_combo.pack(side='left', padx=5)
        ttk.Button(filter_frame, text="Filtrer", 
                  command=self.apply_loan_filter).pack(side='left', padx=5)
        
        # Loans treeview
        tree_frame = ttk.Frame(loans_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ID', 'Lecteur', 'Ouvrage', 'Exemplaire', 'Emprunt', 
                  'Retour Prévu', 'Retour Effectif', 'Statut', 'Jours Retard')
        self.loans_tree = ttk.Treeview(tree_frame, columns=columns, 
                                      show='headings', 
                                      yscrollcommand=v_scroll.set,
                                      xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [50, 150, 200, 100, 100, 100, 100, 100, 80]
        for col, width in zip(columns, col_widths):
            self.loans_tree.heading(col, text=col)
            self.loans_tree.column(col, width=width, minwidth=50)
        
        self.loans_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.loans_tree.yview)
        h_scroll.config(command=self.loans_tree.xview)
        
        # Load loans
        self.refresh_loans()
    
    def refresh_loans(self):
        """Refresh loans list"""
        # Clear tree
        for item in self.loans_tree.get_children():
            self.loans_tree.delete(item)
        
        # Query loans with details
        query = """
        SELECT e.id, 
               u.prenom || ' ' || u.nom as lecteur,
               o.titre as ouvrage,
               ex.code_barre as exemplaire,
               e.date_emprunt,
               e.date_retour_prevue,
               e.date_retour_effective,
               e.statut,
               CASE 
                   WHEN e.statut = 'en_cours' AND date(e.date_retour_prevue) < date('now')
                   THEN julianday('now') - julianday(e.date_retour_prevue)
                   ELSE 0
               END as jours_retard
        FROM Emprunts e
        JOIN Adherents a ON e.adherent_id = a.id
        JOIN Utilisateurs u ON a.user_id = u.id
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        ORDER BY e.date_emprunt DESC
        """
        
        loans = self.db.execute_query(query)
        
        for loan in loans:
            # Format dates
            emprunt = loan[4] if loan[4] else ''
            retour_prev = loan[5] if loan[5] else ''
            retour_eff = loan[6] if loan[6] else ''
            
            # Determine status color
            statut = loan[7]
            jours_retard = int(loan[8]) if loan[8] else 0
            
            if jours_retard > 0 and statut == 'en_cours':
                statut_display = f"RETARD ({jours_retard}j)"
            else:
                statut_display = statut
            
            self.loans_tree.insert('', 'end', values=(
                loan[0], loan[1], loan[2], loan[3], emprunt,
                retour_prev, retour_eff, statut_display, jours_retard
            ))
    
    def apply_loan_filter(self):
        """Apply filter to loans"""
        filter_type = self.loan_filter.get()
        
        # Clear tree
        for item in self.loans_tree.get_children():
            self.loans_tree.delete(item)
        
        # Base query
        base_query = """
        SELECT e.id, 
               u.prenom || ' ' || u.nom as lecteur,
               o.titre as ouvrage,
               ex.code_barre as exemplaire,
               e.date_emprunt,
               e.date_retour_prevue,
               e.date_retour_effective,
               e.statut,
               CASE 
                   WHEN e.statut = 'en_cours' AND date(e.date_retour_prevue) < date('now')
                   THEN julianday('now') - julianday(e.date_retour_prevue)
                   ELSE 0
               END as jours_retard
        FROM Emprunts e
        JOIN Adherents a ON e.adherent_id = a.id
        JOIN Utilisateurs u ON a.user_id = u.id
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        """
        
        # Add filter
        if filter_type == 'en_cours':
            query = base_query + " WHERE e.statut = 'en_cours' ORDER BY e.date_retour_prevue"
        elif filter_type == 'en_retard':
            query = base_query + """ WHERE e.statut = 'en_cours' 
                                    AND date(e.date_retour_prevue) < date('now')
                                    ORDER BY e.date_retour_prevue"""
        elif filter_type == 'retourne':
            query = base_query + " WHERE e.statut = 'retourne' ORDER BY e.date_retour_effective DESC"
        else:
            query = base_query + " ORDER BY e.date_emprunt DESC"
        
        loans = self.db.execute_query(query)
        
        for loan in loans:
            # Format dates
            emprunt = loan[4] if loan[4] else ''
            retour_prev = loan[5] if loan[5] else ''
            retour_eff = loan[6] if loan[6] else ''
            
            # Determine status
            statut = loan[7]
            jours_retard = int(loan[8]) if loan[8] else 0
            
            if jours_retard > 0 and statut == 'en_cours':
                statut_display = f"RETARD ({jours_retard}j)"
            else:
                statut_display = statut
            
            self.loans_tree.insert('', 'end', values=(
                loan[0], loan[1], loan[2], loan[3], emprunt,
                retour_prev, retour_eff, statut_display, jours_retard
            ))
    
    def new_loan(self):
        """Create new loan dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Nouveau Prêt")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Search frame for books
        search_frame = ttk.Frame(dialog)
        search_frame.pack(fill='x', padx=20, pady=(20, 10))
        
        ttk.Label(search_frame, text="Rechercher livre:").pack(side='left', padx=5)
        self.loan_book_search = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.loan_book_search, width=30)
        search_entry.pack(side='left', padx=5)
        ttk.Button(search_frame, text="Rechercher", 
                  command=lambda: self.search_books_for_loan(dialog)).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_books_for_loan(dialog))
        
        # Available books tree
        tree_frame = ttk.Frame(dialog)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=10)
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('ISBN', 'Titre', 'Auteur', 'Exemplaires Disponibles')
        self.available_books_tree = ttk.Treeview(tree_frame, columns=columns, 
                                                show='headings', 
                                                yscrollcommand=v_scroll.set,
                                                height=8)
        
        for col in columns:
            self.available_books_tree.heading(col, text=col)
            self.available_books_tree.column(col, width=150)
        
        self.available_books_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=self.available_books_tree.yview)
        
        # Load available books initially
        self.load_available_books()
        
        # Reader selection
        reader_frame = ttk.Frame(dialog)
        reader_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Label(reader_frame, text="Sélectionner lecteur:").pack(side='left', padx=5)
        
        # Get all readers
        query = """
        SELECT a.id, u.prenom || ' ' || u.nom as nom_complet
        FROM Adherents a
        JOIN Utilisateurs u ON a.user_id = u.id
        WHERE u.role = 'lecteur'
        ORDER BY u.nom
        """
        readers = self.db.execute_query(query)
        
        reader_dict = {f"{r[1]} (ID: {r[0]})": r[0] for r in readers}
        
        self.selected_reader_id = None
        self.selected_reader_var = tk.StringVar()
        
        reader_combo = ttk.Combobox(reader_frame, textvariable=self.selected_reader_var,
                                   values=list(reader_dict.keys()),
                                   state='readonly', width=40)
        reader_combo.pack(side='left', padx=5)
        
        def on_reader_select(event):
            selected = reader_combo.get()
            if selected in reader_dict:
                self.selected_reader_id = reader_dict[selected]
        
        reader_combo.bind('<<ComboboxSelected>>', on_reader_select)
        
        # Loan duration
        duration_frame = ttk.Frame(dialog)
        duration_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Label(duration_frame, text="Durée du prêt (jours):").pack(side='left', padx=5)
        self.loan_duration = tk.IntVar(value=14)
        duration_spin = ttk.Spinbox(duration_frame, from_=1, to=60, 
                                   textvariable=self.loan_duration, width=10)
        duration_spin.pack(side='left', padx=5)
        
        def create_loan():
            """Create new loan"""
            # Get selected book
            selection = self.available_books_tree.selection()
            if not selection:
                messagebox.showerror("Erreur", "Veuillez sélectionner un livre")
                return
            
            if not self.selected_reader_id:
                messagebox.showerror("Erreur", "Veuillez sélectionner un lecteur")
                return
            
            isbn = self.available_books_tree.item(selection[0])['values'][0]
            
            # Get available exemplar for this book
            query = """
            SELECT ex.id 
            FROM Exemplaires ex
            LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
            WHERE ex.ouvrage_isbn = ? AND e.id IS NULL
            LIMIT 1
            """
            exemplar = self.db.execute_query(query, (isbn,))
            
            if not exemplar:
                messagebox.showerror("Erreur", "Aucun exemplaire disponible pour ce livre")
                return
            
            exemplar_id = exemplar[0][0]
            
            # Calculate dates
            from datetime import datetime, timedelta
            today = datetime.now().strftime('%Y-%m-%d')
            return_date = (datetime.now() + timedelta(days=self.loan_duration.get())).strftime('%Y-%m-%d')
            
            # Insert loan
            insert_query = """
            INSERT INTO Emprunts (exemplaire_id, adherent_id, date_emprunt, 
                                 date_retour_prevue, statut)
            VALUES (?, ?, ?, ?, 'en_cours')
            """
            
            try:
                self.db.execute_query(insert_query, (
                    exemplar_id, self.selected_reader_id, today, return_date
                ))
                
                # Update book availability if no more exemplars
                self.update_book_availability(isbn)
                
                messagebox.showinfo("Succès", "Prêt enregistré avec succès")
                self.refresh_loans()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {str(e)}")
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Enregistrer Prêt", command=create_loan).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
    
    def load_available_books(self):
        """Load available books for loan"""
        # Clear tree
        for item in self.available_books_tree.get_children():
            self.available_books_tree.delete(item)
        
        # Query available books (with available exemplars)
        query = """
        SELECT o.isbn, o.titre, o.auteur, 
               COUNT(ex.id) - COUNT(e.id) as disponibles
        FROM Ouvrages o
        JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        GROUP BY o.isbn
        HAVING disponibles > 0
        ORDER BY o.titre
        """
        
        books = self.db.execute_query(query)
        
        for book in books:
            self.available_books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3]
            ))
    
    def search_books_for_loan(self, dialog):
        """Search books for loan dialog"""
        search_term = self.loan_book_search.get().strip()
        
        if not search_term:
            self.load_available_books()
            return
        
        # Clear tree
        for item in self.available_books_tree.get_children():
            self.available_books_tree.delete(item)
        
        # Search query
        query = """
        SELECT o.isbn, o.titre, o.auteur, 
               COUNT(ex.id) - COUNT(e.id) as disponibles
        FROM Ouvrages o
        JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        WHERE o.titre LIKE ? OR o.auteur LIKE ? OR o.isbn LIKE ?
        GROUP BY o.isbn
        HAVING disponibles > 0
        ORDER BY o.titre
        """
        
        search_pattern = f"%{search_term}%"
        books = self.db.execute_query(query, (search_pattern, search_pattern, search_pattern))
        
        for book in books:
            self.available_books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3]
            ))
    
    def update_book_availability(self, isbn):
        """Update book availability status"""
        # Check if any exemplars are still available
        query = """
        SELECT COUNT(ex.id) - COUNT(e.id) as disponibles
        FROM Exemplaires ex
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        WHERE ex.ouvrage_isbn = ?
        """
        
        result = self.db.execute_query(query, (isbn,))[0][0]
        
        # Update availability
        update_query = "UPDATE Ouvrages SET disponible = ? WHERE isbn = ?"
        self.db.execute_query(update_query, (1 if result > 0 else 0, isbn))
    
    def return_loan(self):
        """Return a loan"""
        selection = self.loans_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un prêt")
            return
        
        loan_id = self.loans_tree.item(selection[0])['values'][0]
        statut = self.loans_tree.item(selection[0])['values'][7]
        
        if statut == 'retourne':
            messagebox.showinfo("Information", "Ce prêt est déjà retourné")
            return
        
        # Calculate penalty if late
        jours_retard = self.loans_tree.item(selection[0])['values'][8]
        penalty = 0
        
        if jours_retard > 0:
            penalty = jours_retard * 0.50  # 0.50€ per day
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Enregistrer Retour")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Display loan info
        info_text = f"Prêt ID: {loan_id}\n"
        info_text += f"Lecteur: {self.loans_tree.item(selection[0])['values'][1]}\n"
        info_text += f"Ouvrage: {self.loans_tree.item(selection[0])['values'][2]}\n"
        info_text += f"Exemplaire: {self.loans_tree.item(selection[0])['values'][3]}\n"
        info_text += f"Retour prévu: {self.loans_tree.item(selection[0])['values'][5]}\n"
        
        if jours_retard > 0:
            info_text += f"\n⚠️ RETARD DE {jours_retard} JOURS\n"
            info_text += f"Pénalité: {penalty:.2f} €\n"
        
        ttk.Label(dialog, text=info_text, justify='left').pack(padx=20, pady=20)
        
        # État de retour
        ttk.Label(dialog, text="État de retour:").pack(pady=(10, 5))
        etat_var = tk.StringVar(value='bon')
        etat_combo = ttk.Combobox(dialog, textvariable=etat_var,
                                 values=['bon', 'moyen', 'mauvais'],
                                 state='readonly', width=20)
        etat_combo.pack(pady=(0, 20))
        
        def confirm_return():
            """Confirm return and update database"""
            today = datetime.now().strftime('%Y-%m-%d')
            
            try:
                conn = self.db.get_connection()
                cursor = conn.cursor()
                
                # Update loan status
                update_loan = """
                UPDATE Emprunts 
                SET date_retour_effective = ?, statut = 'retourne'
                WHERE id = ?
                """
                cursor.execute(update_loan, (today, loan_id))
                
                # Update exemplar state
                # Get exemplar ID from loan
                get_exemplar = "SELECT exemplaire_id FROM Emprunts WHERE id = ?"
                cursor.execute(get_exemplar, (loan_id,))
                exemplar_id = cursor.fetchone()[0]
                
                # Update exemplar state
                update_exemplar = "UPDATE Exemplaires SET etat = ? WHERE id = ?"
                cursor.execute(update_exemplar, (etat_var.get(), exemplar_id))
                
                # Update adherent penalty if any
                if penalty > 0:
                    # Get adherent ID
                    get_adherent = "SELECT adherent_id FROM Emprunts WHERE id = ?"
                    cursor.execute(get_adherent, (loan_id,))
                    adherent_id = cursor.fetchone()[0]
                    
                    # Add to cotisation
                    update_cotisation = """
                    UPDATE Adherents 
                    SET cotisation = cotisation + ?
                    WHERE id = ?
                    """
                    cursor.execute(update_cotisation, (penalty, adherent_id))
                
                # Update book availability
                # Get book ISBN from exemplar
                get_isbn = """
                SELECT ouvrage_isbn FROM Exemplaires WHERE id = ?
                """
                cursor.execute(get_isbn, (exemplar_id,))
                isbn = cursor.fetchone()[0]
                
                # Mark book as available
                update_availability = """
                UPDATE Ouvrages 
                SET disponible = 1 
                WHERE isbn = ? AND disponible = 0
                """
                cursor.execute(update_availability, (isbn,))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Retour enregistré avec succès")
                self.refresh_loans()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors du retour: {str(e)}")
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Confirmer Retour", command=confirm_return).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
    
    def show_penalties(self):
        """Show penalties overview"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Pénalités en Cours")
        dialog.geometry("700x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Query penalties (late loans)
        query = """
        SELECT u.prenom || ' ' || u.nom as lecteur,
               o.titre as ouvrage,
               e.date_retour_prevue,
               julianday('now') - julianday(e.date_retour_prevue) as jours_retard,
               (julianday('now') - julianday(e.date_retour_prevue)) * 0.5 as penalite,
               a.cotisation as total_cotisation
        FROM Emprunts e
        JOIN Adherents a ON e.adherent_id = a.id
        JOIN Utilisateurs u ON a.user_id = u.id
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE e.statut = 'en_cours' 
          AND date(e.date_retour_prevue) < date('now')
        ORDER BY jours_retard DESC
        """
        
        penalties = self.db.execute_query(query)
        
        # Summary frame
        summary_frame = ttk.Frame(dialog)
        summary_frame.pack(fill='x', padx=20, pady=20)
        
        total_penalty = sum(p[4] for p in penalties) if penalties else 0
        total_readers = len(set(p[0] for p in penalties)) if penalties else 0
        
        summary_text = f"📊 Résumé des Pénalités\n"
        summary_text += f"Prêts en retard: {len(penalties)}\n"
        summary_text += f"Lecteurs concernés: {total_readers}\n"
        summary_text += f"Total des pénalités: {total_penalty:.2f} €"
        
        ttk.Label(summary_frame, text=summary_text, 
                 font=('Arial', 12, 'bold')).pack()
        
        # Penalties treeview
        tree_frame = ttk.Frame(dialog)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=(0, 20))
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('Lecteur', 'Ouvrage', 'Retour Prévu', 'Jours Retard', 'Pénalité', 'Cotisation Totale')
        penalties_tree = ttk.Treeview(tree_frame, columns=columns, 
                                     show='headings', 
                                     yscrollcommand=v_scroll.set,
                                     height=10)
        
        col_widths = [150, 200, 100, 80, 80, 100]
        for col, width in zip(columns, col_widths):
            penalties_tree.heading(col, text=col)
            penalties_tree.column(col, width=width)
        
        penalties_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=penalties_tree.yview)
        
        # Add penalties to tree
        for penalty in penalties:
            jours_retard = int(penalty[3]) if penalty[3] else 0
            penalite = float(penalty[4]) if penalty[4] else 0.0
            cotisation = float(penalty[5]) if penalty[5] else 0.0
            
            penalties_tree.insert('', 'end', values=(
                penalty[0], penalty[1], penalty[2],
                jours_retard, f"{penalite:.2f} €", f"{cotisation:.2f} €"
            ))
    
    def export_loans(self):
        """Export loans to CSV"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Exporter les prêts"
        )
        
        if not file_path:
            return
        
        try:
            # Get all loans based on current filter
            filter_type = self.loan_filter.get()
            
            base_query = """
            SELECT u.prenom || ' ' || u.nom as lecteur,
                   o.titre as ouvrage,
                   ex.code_barre as exemplaire,
                   e.date_emprunt,
                   e.date_retour_prevue,
                   e.date_retour_effective,
                   e.statut
            FROM Emprunts e
            JOIN Adherents a ON e.adherent_id = a.id
            JOIN Utilisateurs u ON a.user_id = u.id
            JOIN Exemplaires ex ON e.exemplaire_id = ex.id
            JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
            """
            
            if filter_type == 'en_cours':
                query = base_query + " WHERE e.statut = 'en_cours'"
            elif filter_type == 'en_retard':
                query = base_query + """ WHERE e.statut = 'en_cours' 
                                        AND date(e.date_retour_prevue) < date('now')"""
            elif filter_type == 'retourne':
                query = base_query + " WHERE e.statut = 'retourne'"
            else:
                query = base_query
            
            query += " ORDER BY e.date_emprunt DESC"
            
            loans = self.db.execute_query(query)
            
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile, delimiter=';')
                
                # Write header
                writer.writerow(['Lecteur', 'Ouvrage', 'Exemplaire', 'Date Emprunt',
                                'Date Retour Prévue', 'Date Retour Effectif', 'Statut'])
                
                # Write data
                for loan in loans:
                    writer.writerow([
                        loan[0], loan[1], loan[2],
                        loan[3] if loan[3] else '',
                        loan[4] if loan[4] else '',
                        loan[5] if loan[5] else '',
                        loan[6]
                    ])
            
            messagebox.showinfo("Succès", f"Prêts exportés vers:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'export: {str(e)}")
    
    def create_statistics_tab(self, notebook):
        """Create statistics tab"""
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="📊 Statistiques")
        
        # Refresh button
        btn_frame = ttk.Frame(stats_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Actualiser Statistiques", 
                  command=self.refresh_statistics).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Exporter Rapport", 
                  command=self.export_statistics).pack(side='left', padx=5)
        
        # Statistics container
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Create notebook for different stats
        stats_notebook = ttk.Notebook(stats_container)
        stats_notebook.pack(expand=True, fill='both')
        
        # General stats frame
        general_frame = ttk.Frame(stats_notebook)
        stats_notebook.add(general_frame, text="Général")
        
        # Readers stats frame
        readers_frame = ttk.Frame(stats_notebook)
        stats_notebook.add(readers_frame, text="Lecteurs")
        
        # Books stats frame
        books_frame = ttk.Frame(stats_notebook)
        stats_notebook.add(books_frame, text="Ouvrages")
        
        # Store frames for later use
        self.stats_frames = {
            'general': general_frame,
            'readers': readers_frame,
            'books': books_frame
        }
        
        # Load statistics initially
        self.refresh_statistics()
    
    def refresh_statistics(self):
        """Refresh all statistics"""
        self.load_general_stats()
        self.load_reader_stats()
        self.load_book_stats()
    
    def load_general_stats(self):
        """Load general statistics"""
        frame = self.stats_frames['general']
        
        # Clear frame
        for widget in frame.winfo_children():
            widget.destroy()
        
        # Get statistics
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        # Total books
        cursor.execute("SELECT COUNT(*) FROM Ouvrages")
        total_books = cursor.fetchone()[0]
        
        # Total exemplars
        cursor.execute("SELECT COUNT(*) FROM Exemplaires")
        total_exemplars = cursor.fetchone()[0]
        
        # Total readers
        cursor.execute("SELECT COUNT(*) FROM Utilisateurs WHERE role = 'lecteur'")
        total_readers = cursor.fetchone()[0]
        
        # Active loans
        cursor.execute("SELECT COUNT(*) FROM Emprunts WHERE statut = 'en_cours'")
        active_loans = cursor.fetchone()[0]
        
        # Late loans
        cursor.execute("""
        SELECT COUNT(*) FROM Emprunts 
        WHERE statut = 'en_cours' AND date(date_retour_prevue) < date('now')
        """)
        late_loans = cursor.fetchone()[0]
        
        # Total loans this month
        cursor.execute("""
        SELECT COUNT(*) FROM Emprunts 
        WHERE strftime('%Y-%m', date_emprunt) = strftime('%Y-%m', 'now')
        """)
        loans_this_month = cursor.fetchone()[0]
        
        # Most popular category
        cursor.execute("""
        SELECT o.categorie, COUNT(e.id) as count
        FROM Emprunts em
        JOIN Exemplaires ex ON em.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE o.categorie IS NOT NULL AND o.categorie != ''
        GROUP BY o.categorie
        ORDER BY count DESC
        LIMIT 1
        """)
        popular_category = cursor.fetchone()
        
        conn.close()
        
        # Display statistics
        stats_text = "📈 STATISTIQUES GÉNÉRALES\n\n"
        stats_text += f"📚 Ouvrages: {total_books}\n"
        stats_text += f"📖 Exemplaires: {total_exemplars}\n"
        stats_text += f"👥 Lecteurs inscrits: {total_readers}\n"
        stats_text += f"📋 Prêts en cours: {active_loans}\n"
        stats_text += f"⚠️  Prêts en retard: {late_loans}\n"
        stats_text += f"📅 Prêts ce mois: {loans_this_month}\n"
        
        if popular_category:
            stats_text += f"🏆 Catégorie la plus populaire: {popular_category[0]} ({popular_category[1]} prêts)\n"
        
        # Loan rate (loans per book)
        if total_books > 0:
            cursor.execute("SELECT COUNT(*) FROM Emprunts")
            total_loans = cursor.fetchone()[0]
            loan_rate = total_loans / total_books
            stats_text += f"📊 Taux de rotation: {loan_rate:.2f} prêts/livre\n"
        
        # Create label with statistics
        stats_label = ttk.Label(frame, text=stats_text, justify='left',
                               font=('Arial', 12))
        stats_label.pack(padx=20, pady=20)
        
        # Add some visual indicators
        canvas = tk.Canvas(frame, width=600, height=200, bg='white')
        canvas.pack(padx=20, pady=10)
        
        # Draw simple bars
        max_val = max(total_books, total_exemplars, total_readers, active_loans) or 1
        
        bar_width = 80
        spacing = 100
        base_y = 180
        
        colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12']
        
        data = [
            ("Livres", total_books),
            ("Exemplaires", total_exemplars),
            ("Lecteurs", total_readers),
            ("Prêts Actifs", active_loans)
        ]
        
        for i, (label, value) in enumerate(data):
            x = 50 + i * spacing
            height = (value / max_val) * 150
            
            # Draw bar
            canvas.create_rectangle(x, base_y - height, x + bar_width, base_y,
                                   fill=colors[i % len(colors)], outline='black')
            
            # Draw value
            canvas.create_text(x + bar_width/2, base_y - height - 10,
                              text=str(value), font=('Arial', 10, 'bold'))
            
            # Draw label
            canvas.create_text(x + bar_width/2, base_y + 15,
                              text=label, font=('Arial', 9))
    
    def load_reader_stats(self):
        """Load reader statistics"""
        frame = self.stats_frames['readers']
        
        # Clear frame
        for widget in frame.winfo_children():
            widget.destroy()
        
        # Get top readers
        query = """
        SELECT u.prenom || ' ' || u.nom as lecteur,
               COUNT(e.id) as total_prets,
               SUM(CASE WHEN em.statut = 'en_cours' THEN 1 ELSE 0 END) as prets_en_cours,
               SUM(CASE WHEN em.statut = 'en_cours' AND date(em.date_retour_prevue) < date('now') 
                   THEN 1 ELSE 0 END) as retards,
               a.cotisation
        FROM Adherents a
        JOIN Utilisateurs u ON a.user_id = u.id
        LEFT JOIN Emprunts em ON a.id = em.adherent_id
        LEFT JOIN Exemplaires e ON em.exemplaire_id = e.id
        WHERE u.role = 'lecteur'
        GROUP BY a.id
        ORDER BY total_prets DESC
        LIMIT 10
        """
        
        readers = self.db.execute_query(query)
        
        # Display header
        header_frame = ttk.Frame(frame)
        header_frame.pack(fill='x', padx=20, pady=(20, 10))
        
        ttk.Label(header_frame, text="TOP 10 LECTEURS LES PLUS ACTIFS", 
                 font=('Arial', 14, 'bold')).pack()
        
        # Create treeview
        tree_frame = ttk.Frame(frame)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=(0, 20))
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('Lecteur', 'Total Prêts', 'Prêts en Cours', 'Retards', 'Cotisation')
        readers_tree = ttk.Treeview(tree_frame, columns=columns, 
                                   show='headings', 
                                   yscrollcommand=v_scroll.set,
                                   height=10)
        
        col_widths = [200, 80, 80, 80, 100]
        for col, width in zip(columns, col_widths):
            readers_tree.heading(col, text=col)
            readers_tree.column(col, width=width)
        
        readers_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=readers_tree.yview)
        
        # Add readers to tree
        for reader in readers:
            cotisation = f"{reader[4]:.2f} €" if reader[4] else "0.00 €"
            readers_tree.insert('', 'end', values=(
                reader[0], reader[1], reader[2], reader[3], cotisation
            ))
        
        # Summary statistics
        summary_frame = ttk.Frame(frame)
        summary_frame.pack(fill='x', padx=20, pady=10)
        
        if readers:
            avg_loans = sum(r[1] for r in readers) / len(readers)
            total_delays = sum(r[3] for r in readers)
            total_penalty = sum(r[4] for r in readers if r[4])
            
            summary_text = f"📊 Moyenne prêts/lecteur: {avg_loans:.1f} | "
            summary_text += f"Total retards: {total_delays} | "
            summary_text += f"Total pénalités: {total_penalty:.2f} €"
            
            ttk.Label(summary_frame, text=summary_text, 
                     font=('Arial', 10)).pack()
    
    def load_book_stats(self):
        """Load book statistics"""
        frame = self.stats_frames['books']
        
        # Clear frame
        for widget in frame.winfo_children():
            widget.destroy()
        
        # Get top books
        query = """
        SELECT o.titre, o.auteur, o.categorie,
               COUNT(em.id) as total_prets,
               COUNT(DISTINCT ex.id) as exemplaires
        FROM Ouvrages o
        JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts em ON ex.id = em.exemplaire_id
        GROUP BY o.isbn
        ORDER BY total_prets DESC
        LIMIT 15
        """
        
        books = self.db.execute_query(query)
        
        # Display header
        header_frame = ttk.Frame(frame)
        header_frame.pack(fill='x', padx=20, pady=(20, 10))
        
        ttk.Label(header_frame, text="TOP 15 OUVRAGES LES PLUS EMPRUNTÉS", 
                 font=('Arial', 14, 'bold')).pack()
        
        # Create treeview
        tree_frame = ttk.Frame(frame)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=(0, 20))
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('Titre', 'Auteur', 'Catégorie', 'Prêts', 'Exemplaires', 'Taux Rotation')
        books_tree = ttk.Treeview(tree_frame, columns=columns, 
                                 show='headings', 
                                 yscrollcommand=v_scroll.set,
                                 height=10)
        
        col_widths = [250, 150, 100, 60, 80, 80]
        for col, width in zip(columns, col_widths):
            books_tree.heading(col, text=col)
            books_tree.column(col, width=width)
        
        books_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=books_tree.yview)
        
        # Add books to tree
        for book in books:
            exemplaires = book[4] or 1
            taux = book[3] / exemplaires if exemplaires > 0 else 0
            
            books_tree.insert('', 'end', values=(
                book[0], book[1], book[2] or 'Non catégorisé',
                book[3], exemplaires, f"{taux:.1f}"
            ))
        
        # Categories statistics
        cat_frame = ttk.Frame(frame)
        cat_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Label(cat_frame, text="📊 STATISTIQUES PAR CATÉGORIE", 
                 font=('Arial', 12, 'bold')).pack()
        
        # Get category stats
        cat_query = """
        SELECT o.categorie, COUNT(DISTINCT o.isbn) as livres, COUNT(em.id) as prets
        FROM Ouvrages o
        LEFT JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts em ON ex.id = em.exemplaire_id
        WHERE o.categorie IS NOT NULL AND o.categorie != ''
        GROUP BY o.categorie
        ORDER BY prets DESC
        LIMIT 10
        """
        
        categories = self.db.execute_query(cat_query)
        
        cat_text = ""
        for cat in categories:
            taux = cat[2] / cat[1] if cat[1] > 0 else 0
            cat_text += f"{cat[0]}: {cat[1]} livres, {cat[2]} prêts (taux: {taux:.1f})\n"
        
        ttk.Label(cat_frame, text=cat_text, justify='left').pack()
    
    def export_statistics(self):
        """Export statistics to file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Exporter les statistiques"
        )
        
        if not file_path:
            return
        
        try:
            # Collect all statistics
            report = "RAPPORT STATISTIQUES - SYSTÈME DE GESTION DE BIBLIOTHÈQUE\n"
            report += "=" * 60 + "\n\n"
            
            # General stats
            report += "1. STATISTIQUES GÉNÉRALES\n"
            report += "-" * 40 + "\n"
            
            conn = self.db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM Ouvrages")
            total_books = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Exemplaires")
            total_exemplars = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Utilisateurs WHERE role = 'lecteur'")
            total_readers = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Emprunts WHERE statut = 'en_cours'")
            active_loans = cursor.fetchone()[0]
            
            cursor.execute("""
            SELECT COUNT(*) FROM Emprunts 
            WHERE statut = 'en_cours' AND date(date_retour_prevue) < date('now')
            """)
            late_loans = cursor.fetchone()[0]
            
            report += f"Ouvrages: {total_books}\n"
            report += f"Exemplaires: {total_exemplars}\n"
            report += f"Lecteurs: {total_readers}\n"
            report += f"Prêts en cours: {active_loans}\n"
            report += f"Prêts en retard: {late_loans}\n\n"
            
            # Top readers
            report += "2. TOP 10 LECTEURS\n"
            report += "-" * 40 + "\n"
            
            readers_query = """
            SELECT u.prenom || ' ' || u.nom as lecteur,
                   COUNT(e.id) as total_prets,
                   a.cotisation
            FROM Adherents a
            JOIN Utilisateurs u ON a.user_id = u.id
            LEFT JOIN Emprunts em ON a.id = em.adherent_id
            LEFT JOIN Exemplaires e ON em.exemplaire_id = e.id
            WHERE u.role = 'lecteur'
            GROUP BY a.id
            ORDER BY total_prets DESC
            LIMIT 10
            """
            
            readers = self.db.execute_query(readers_query)
            
            for i, reader in enumerate(readers, 1):
                report += f"{i}. {reader[0]} - {reader[1]} prêts - Cotisation: {reader[2]:.2f} €\n"
            
            report += "\n"
            
            # Top books
            report += "3. TOP 10 OUVRAGES\n"
            report += "-" * 40 + "\n"
            
            books_query = """
            SELECT o.titre, o.auteur, COUNT(em.id) as total_prets
            FROM Ouvrages o
            JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
            LEFT JOIN Emprunts em ON ex.id = em.exemplaire_id
            GROUP BY o.isbn
            ORDER BY total_prets DESC
            LIMIT 10
            """
            
            books = self.db.execute_query(books_query)
            
            for i, book in enumerate(books, 1):
                report += f"{i}. {book[0]} ({book[1]}) - {book[2]} prêts\n"
            
            report += "\n"
            
            # Categories
            report += "4. STATISTIQUES PAR CATÉGORIE\n"
            report += "-" * 40 + "\n"
            
            cat_query = """
            SELECT o.categorie, COUNT(DISTINCT o.isbn) as livres, COUNT(em.id) as prets
            FROM Ouvrages o
            LEFT JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
            LEFT JOIN Emprunts em ON ex.id = em.exemplaire_id
            WHERE o.categorie IS NOT NULL AND o.categorie != ''
            GROUP BY o.categorie
            ORDER BY prets DESC
            """
            
            categories = self.db.execute_query(cat_query)
            
            for cat in categories:
                taux = cat[2] / cat[1] if cat[1] > 0 else 0
                report += f"{cat[0]}: {cat[1]} livres, {cat[2]} prêts (taux: {taux:.1f})\n"
            
            report += "\n"
            report += f"Rapport généré le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            conn.close()
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(report)
            
            messagebox.showinfo("Succès", f"Rapport exporté vers:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'export: {str(e)}")
    
    def create_system_tab(self, notebook):
        """Create system management tab"""
        system_frame = ttk.Frame(notebook)
        notebook.add(system_frame, text="⚙️ Système")
        
        # Backup section
        backup_frame = ttk.LabelFrame(system_frame, text="Sauvegarde", padding=20)
        backup_frame.pack(fill='x', padx=20, pady=20)
        
        ttk.Button(backup_frame, text="Sauvegarder Base de Données", 
                  command=self.backup_database).pack(pady=5)
        
        ttk.Button(backup_frame, text="Restaurer Base de Données", 
                  command=self.restore_database).pack(pady=5)
        
        # Import/Export section
        io_frame = ttk.LabelFrame(system_frame, text="Import/Export", padding=20)
        io_frame.pack(fill='x', padx=20, pady=20)
        
        ttk.Button(io_frame, text="Importer Catalogue (CSV)", 
                  command=self.import_catalog).pack(pady=5)
        
        ttk.Button(io_frame, text="Exporter Catalogue (CSV)", 
                  command=self.export_catalog).pack(pady=5)
        
        # System info section
        info_frame = ttk.LabelFrame(system_frame, text="Informations Système", padding=20)
        info_frame.pack(fill='x', padx=20, pady=20)
        
        import platform
        import socket
        import getpass
        
        system_info = f"Système: {platform.system()} {platform.release()}\n"
        system_info += f"Utilisateur: {getpass.getuser()}\n"
        system_info += f"Hôte: {socket.gethostname()}\n"
        system_info += f"Python: {platform.python_version()}\n"
        
        # Database info
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        table_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM Ouvrages")
        book_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM Utilisateurs")
        user_count = cursor.fetchone()[0]
        
        system_info += f"\nBase de données:\n"
        system_info += f"  Tables: {table_count}\n"
        system_info += f"  Ouvrages: {book_count}\n"
        system_info += f"  Utilisateurs: {user_count}\n"
        
        conn.close()
        
        ttk.Label(info_frame, text=system_info, justify='left').pack()
    
    def backup_database(self):
        """Backup database"""
        import shutil
        import os
        from datetime import datetime
        
        backup_dir = "backups"
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"library_backup_{timestamp}.db")
        
        try:
            shutil.copy2("data/library.db", backup_path)
            messagebox.showinfo("Succès", f"Sauvegarde créée:\n{backup_path}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde: {str(e)}")
    
    def restore_database(self):
        """Restore database from backup"""
        file_path = filedialog.askopenfilename(
            title="Sélectionner la sauvegarde",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
        
        if messagebox.askyesno("Confirmation", 
                              "Voulez-vous vraiment restaurer cette sauvegarde?\n"
                              "Toutes les données actuelles seront remplacées."):
            try:
                import shutil
                # Create backup of current database first
                import os
                from datetime import datetime
                
                backup_dir = "backups"
                os.makedirs(backup_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                current_backup = os.path.join(backup_dir, f"pre_restore_{timestamp}.db")
                
                shutil.copy2("data/library.db", current_backup)
                
                # Restore selected backup
                shutil.copy2(file_path, "data/library.db")
                
                messagebox.showinfo("Succès", 
                                  f"Base de données restaurée avec succès.\n"
                                  f"Sauvegarde précédente: {current_backup}")
                
                # Restart application
                self.auth.logout()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la restauration: {str(e)}")
    
    def import_catalog(self):
        """Import catalog from CSV"""
        file_path = filedialog.askopenfilename(
            title="Sélectionner le fichier CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            import csv
            
            with open(file_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile, delimiter=';')
                next(reader)  # Skip header
                
                imported = 0
                errors = 0
                
                for row in reader:
                    if len(row) >= 6:
                        try:
                            # Check if book exists
                            check_query = "SELECT COUNT(*) FROM Ouvrages WHERE isbn = ?"
                            exists = self.db.execute_query(check_query, (row[0],))[0][0]
                            
                            if exists == 0:
                                insert_query = """
                                INSERT INTO Ouvrages (isbn, titre, auteur, editeur, annee, categorie, disponible)
                                VALUES (?, ?, ?, ?, ?, ?, 1)
                                """
                                
                                annee = int(row[4]) if row[4].isdigit() else None
                                categorie = row[5] if row[5] else 'Général'
                                
                                self.db.execute_query(insert_query, (
                                    row[0], row[1], row[2], row[3], annee, categorie
                                ))
                                imported += 1
                        except Exception:
                            errors += 1
            
            messagebox.showinfo("Import terminé", 
                              f"Import réussi: {imported} ouvrages\n"
                              f"Erreurs: {errors}")
            self.refresh_books()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'import: {str(e)}")
    
    def export_catalog(self):
        """Export full catalog to CSV"""
        self.export_books_csv()  # Reuse existing method
    
    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def logout(self):
        """Logout and return to login screen"""
        self.auth.logout()
        # Import here to avoid circular imports
        from app.gui import LibraryApp
        LibraryApp(self.root)

# This is getting very long. Let me continue with the Librarian and Reader panels in separate messages.