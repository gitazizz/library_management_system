import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from app.database import Database
from datetime import datetime, timedelta
import csv

class LibrarianPanel:
    def __init__(self, root, auth):
        self.root = root
        self.auth = auth
        self.db = Database()
        self.user = auth.get_current_user()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup librarian interface"""
        self.clear_window()
        
        # Title bar
        title_frame = tk.Frame(self.root, bg="#3498db", height=60)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)
        
        ttk.Label(title_frame, text=f"Bibliothécaire - {self.user['prenom']} {self.user['nom']}",
                 style='Title.TLabel', foreground='white', background="#3498db").pack(side='left', padx=20)
        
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
        self.create_loans_tab(notebook)
        self.create_books_tab(notebook)
        self.create_readers_tab(notebook)
        self.create_reservations_tab(notebook)
    
    def create_loans_tab(self, notebook):
        """Create loan management tab"""
        loans_frame = ttk.Frame(notebook)
        notebook.add(loans_frame, text="📋 Prêts & Retours")
        
        # Top buttons frame
        btn_frame = ttk.Frame(loans_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Nouveau Prêt", 
                  command=self.new_loan).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Enregistrer Retour", 
                  command=self.return_loan).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Voir Retards", 
                  command=self.show_delays).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_loans).pack(side='left', padx=5)
        
        # Filter frame
        filter_frame = ttk.Frame(loans_frame)
        filter_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Filtrer par:").pack(side='left', padx=5)
        
        self.loan_filter = tk.StringVar(value='en_cours')
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.loan_filter,
                                   values=['tous', 'en_cours', 'en_retard', 'retourne'],
                                   width=15, state='readonly')
        filter_combo.pack(side='left', padx=5)
        ttk.Button(filter_frame, text="Filtrer", 
                  command=self.apply_loan_filter).pack(side='left', padx=5)
        
        # Search reader
        search_frame = ttk.Frame(loans_frame)
        search_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(search_frame, text="Rechercher lecteur:").pack(side='left', padx=5)
        self.reader_search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.reader_search_var, width=30)
        search_entry.pack(side='left', padx=5)
        ttk.Button(search_frame, text="Rechercher", 
                  command=self.search_reader_loans).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_reader_loans())
        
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
    
    def search_reader_loans(self):
        """Search loans by reader name"""
        search_term = self.reader_search_var.get().strip()
        
        if not search_term:
            self.apply_loan_filter()
            return
        
        # Clear tree
        for item in self.loans_tree.get_children():
            self.loans_tree.delete(item)
        
        # Base query with search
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
        WHERE u.nom LIKE ? OR u.prenom LIKE ?
        """
        
        # Add filter if not 'tous'
        filter_type = self.loan_filter.get()
        if filter_type == 'en_cours':
            query = base_query + " AND e.statut = 'en_cours'"
        elif filter_type == 'en_retard':
            query = base_query + """ AND e.statut = 'en_cours' 
                                    AND date(e.date_retour_prevue) < date('now')"""
        elif filter_type == 'retourne':
            query = base_query + " AND e.statut = 'retourne'"
        else:
            query = base_query
        
        query += " ORDER BY e.date_emprunt DESC"
        
        search_pattern = f"%{search_term}%"
        loans = self.db.execute_query(query, (search_pattern, search_pattern))
        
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
        
        # Check reader status
        def check_reader_status():
            if self.selected_reader_id:
                # Check if reader has too many loans
                query = """
                SELECT COUNT(*) FROM Emprunts 
                WHERE adherent_id = ? AND statut = 'en_cours'
                """
                active_loans = self.db.execute_query(query, (self.selected_reader_id,))[0][0]
                
                # Check if reader has penalties
                query = "SELECT cotisation FROM Adherents WHERE id = ?"
                cotisation = self.db.execute_query(query, (self.selected_reader_id,))[0][0]
                
                status_text = ""
                if active_loans >= 5:
                    status_text += f"⚠️ Attention: {active_loans}/5 prêts actifs\n"
                if cotisation > 0:
                    status_text += f"💶 Cotisation due: {cotisation:.2f} €\n"
                
                if status_text:
                    messagebox.showwarning("Statut Lecteur", status_text)
        
        ttk.Button(duration_frame, text="Vérifier Statut Lecteur", 
                  command=check_reader_status).pack(side='left', padx=20)
        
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
            
            # Check if reader has too many active loans
            query = """
            SELECT COUNT(*) FROM Emprunts 
            WHERE adherent_id = ? AND statut = 'en_cours'
            """
            active_loans = self.db.execute_query(query, (self.selected_reader_id,))[0][0]
            
            if active_loans >= 5:
                if not messagebox.askyesno("Confirmation", 
                                          f"Ce lecteur a déjà {active_loans} prêts actifs.\n"
                                          f"Voulez-vous quand même procéder?"):
                    return
            
            # Calculate dates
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
        
        if 'retourne' in statut.lower():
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
    
    def show_delays(self):
        """Show delayed loans"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Prêts en Retard")
        dialog.geometry("800x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Query delayed loans
        query = """
        SELECT e.id, 
               u.prenom || ' ' || u.nom as lecteur,
               o.titre as ouvrage,
               ex.code_barre as exemplaire,
               e.date_retour_prevue,
               julianday('now') - julianday(e.date_retour_prevue) as jours_retard,
               (julianday('now') - julianday(e.date_retour_prevue)) * 0.5 as penalite,
               u.email,
               a.telephone
        FROM Emprunts e
        JOIN Adherents a ON e.adherent_id = a.id
        JOIN Utilisateurs u ON a.user_id = u.id
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE e.statut = 'en_cours' 
          AND date(e.date_retour_prevue) < date('now')
        ORDER BY jours_retard DESC
        """
        
        delays = self.db.execute_query(query)
        
        # Summary
        summary_frame = ttk.Frame(dialog)
        summary_frame.pack(fill='x', padx=20, pady=20)
        
        total_delays = len(delays)
        total_penalty = sum(d[6] for d in delays) if delays else 0
        avg_delay = sum(d[5] for d in delays) / total_delays if total_delays > 0 else 0
        
        summary_text = f"📊 RAPPORT DES RETARDS\n\n"
        summary_text += f"Prêts en retard: {total_delays}\n"
        summary_text += f"Retard moyen: {avg_delay:.1f} jours\n"
        summary_text += f"Pénalités totales: {total_penalty:.2f} €"
        
        ttk.Label(summary_frame, text=summary_text, 
                 font=('Arial', 12, 'bold')).pack()
        
        # Delays treeview
        tree_frame = ttk.Frame(dialog)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=(0, 20))
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('ID', 'Lecteur', 'Ouvrage', 'Retour Prévu', 'Jours', 'Pénalité', 'Contact')
        delays_tree = ttk.Treeview(tree_frame, columns=columns, 
                                  show='headings', 
                                  yscrollcommand=v_scroll.set,
                                  height=12)
        
        col_widths = [50, 150, 200, 100, 60, 80, 150]
        for col, width in zip(columns, col_widths):
            delays_tree.heading(col, text=col)
            delays_tree.column(col, width=width)
        
        delays_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=delays_tree.yview)
        
        # Add delays to tree
        for delay in delays:
            contact = f"{delay[7]}\n{delay[8]}" if delay[8] else delay[7]
            jours = int(delay[5]) if delay[5] else 0
            penalite = f"{delay[6]:.2f} €" if delay[6] else "0.00 €"
            
            delays_tree.insert('', 'end', values=(
                delay[0], delay[1], delay[2], delay[4], jours, penalite, contact
            ))
        
        # Action buttons
        action_frame = ttk.Frame(dialog)
        action_frame.pack(pady=10)
        
        def send_reminders():
            """Send reminders for delayed loans"""
            if not delays:
                messagebox.showinfo("Information", "Aucun prêt en retard")
                return
            
            # In a real application, this would send emails
            # Here we'll just show a summary
            readers = set(d[1] for d in delays)
            messagebox.showinfo("Rappels", 
                              f"Rappels envoyés à {len(readers)} lecteur(s)\n"
                              f"Total pénalités: {total_penalty:.2f} €")
        
        ttk.Button(action_frame, text="Envoyer Rappels", 
                  command=send_reminders).pack(side='left', padx=10)
        
        def export_delays():
            """Export delays to CSV"""
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                title="Exporter les retards"
            )
            
            if not file_path:
                return
            
            try:
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile, delimiter=';')
                    
                    # Write header
                    writer.writerow(['Lecteur', 'Ouvrage', 'Exemplaire', 
                                    'Retour Prévu', 'Jours Retard', 'Pénalité', 'Email', 'Téléphone'])
                    
                    # Write data
                    for delay in delays:
                        writer.writerow([
                            delay[1], delay[2], delay[3], delay[4],
                            int(delay[5]) if delay[5] else 0,
                            f"{delay[6]:.2f}" if delay[6] else "0.00",
                            delay[7], delay[8] if delay[8] else ''
                        ])
                
                messagebox.showinfo("Succès", f"Retards exportés vers:\n{file_path}")
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'export: {str(e)}")
        
        ttk.Button(action_frame, text="Exporter", 
                  command=export_delays).pack(side='left', padx=10)
    
    def create_books_tab(self, notebook):
        """Create book management tab (limited permissions)"""
        books_frame = ttk.Frame(notebook)
        notebook.add(books_frame, text="📚 Catalogue")
        
        # Top buttons frame
        btn_frame = ttk.Frame(books_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Rechercher", 
                  command=self.search_books).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Ajouter Exemplaire", 
                  command=self.add_exemplar).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_books).pack(side='left', padx=5)
        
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
        search_entry.bind('<Return>', lambda e: self.search_books())
        
        # Availability filter
        ttk.Label(search_frame, text="Disponibilité:").pack(side='left', padx=(20, 5))
        self.availability_filter = tk.StringVar(value='tous')
        avail_combo = ttk.Combobox(search_frame, textvariable=self.availability_filter,
                                  values=['tous', 'disponible', 'indisponible'],
                                  width=15, state='readonly')
        avail_combo.pack(side='left', padx=5)
        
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
                  'Disponible', 'Exemplaires', 'Ex. Disponibles')
        self.books_tree = ttk.Treeview(tree_frame, columns=columns, 
                                      show='headings', 
                                      yscrollcommand=v_scroll.set,
                                      xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [120, 200, 150, 150, 80, 100, 100, 100, 100]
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
        
        # Query books with detailed availability
        query = """
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(e.id) as total_exemplaires,
               COUNT(e.id) - COUNT(em.id) as disponibles
        FROM Ouvrages o
        LEFT JOIN Exemplaires e ON o.isbn = e.ouvrage_isbn
        LEFT JOIN Emprunts em ON e.id = em.exemplaire_id AND em.statut = 'en_cours'
        GROUP BY o.isbn
        ORDER BY o.titre
        """
        
        books = self.db.execute_query(query)
        
        for book in books:
            disponible = "Oui" if book[6] else "Non"
            self.books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7], book[8]
            ))
    
    def search_books(self):
        """Search books by criteria"""
        search_term = self.book_search_term.get().strip()
        search_type = self.book_search_type.get()
        availability = self.availability_filter.get()
        
        # Clear tree
        for item in self.books_tree.get_children():
            self.books_tree.delete(item)
        
        # Base query
        base_query = """
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(e.id) as total_exemplaires,
               COUNT(e.id) - COUNT(em.id) as disponibles
        FROM Ouvrages o
        LEFT JOIN Exemplaires e ON o.isbn = e.ouvrage_isbn
        LEFT JOIN Emprunts em ON e.id = em.exemplaire_id AND em.statut = 'en_cours'
        """
        
        # Build WHERE clause
        conditions = []
        params = []
        
        if search_term:
            if search_type == 'titre':
                conditions.append("o.titre LIKE ?")
                params.append(f"%{search_term}%")
            elif search_type == 'auteur':
                conditions.append("o.auteur LIKE ?")
                params.append(f"%{search_term}%")
            elif search_type == 'isbn':
                conditions.append("o.isbn LIKE ?")
                params.append(f"%{search_term}%")
            elif search_type == 'categorie':
                conditions.append("o.categorie LIKE ?")
                params.append(f"%{search_term}%")
            elif search_type == 'editeur':
                conditions.append("o.editeur LIKE ?")
                params.append(f"%{search_term}%")
        
        if availability == 'disponible':
            conditions.append("o.disponible = 1")
        elif availability == 'indisponible':
            conditions.append("o.disponible = 0")
        
        # Combine conditions
        if conditions:
            base_query += " WHERE " + " AND ".join(conditions)
        
        base_query += " GROUP BY o.isbn ORDER BY o.titre"
        
        books = self.db.execute_query(base_query, tuple(params))
        
        for book in books:
            disponible = "Oui" if book[6] else "Non"
            self.books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7], book[8]
            ))
    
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
    
    def create_readers_tab(self, notebook):
        """Create readers management tab"""
        readers_frame = ttk.Frame(notebook)
        notebook.add(readers_frame, text="👥 Lecteurs")
        
        # Top buttons frame
        btn_frame = ttk.Frame(readers_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Rechercher", 
                  command=self.search_readers).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Voir Historique", 
                  command=self.view_reader_history).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_readers).pack(side='left', padx=5)
        
        # Search frame
        search_frame = ttk.Frame(readers_frame)
        search_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(search_frame, text="Rechercher:").pack(side='left', padx=5)
        self.reader_search_tab_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.reader_search_tab_var, width=30)
        search_entry.pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_readers())
        
        # Readers treeview
        tree_frame = ttk.Frame(readers_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ID', 'Nom', 'Prénom', 'Email', 'Téléphone', 'Inscription', 
                  'Prêts Actifs', 'Cotisation')
        self.readers_tree = ttk.Treeview(tree_frame, columns=columns, 
                                        show='headings', 
                                        yscrollcommand=v_scroll.set,
                                        xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [50, 100, 100, 150, 100, 100, 80, 80]
        for col, width in zip(columns, col_widths):
            self.readers_tree.heading(col, text=col)
            self.readers_tree.column(col, width=width, minwidth=50)
        
        self.readers_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.readers_tree.yview)
        h_scroll.config(command=self.readers_tree.xview)
        
        # Load readers
        self.refresh_readers()
    
    def refresh_readers(self):
        """Refresh readers list"""
        # Clear tree
        for item in self.readers_tree.get_children():
            self.readers_tree.delete(item)
        
        # Query readers with loan info
        query = """
        SELECT a.id, u.nom, u.prenom, u.email, a.telephone, 
               a.date_inscription,
               COUNT(CASE WHEN em.statut = 'en_cours' THEN 1 END) as prets_actifs,
               a.cotisation
        FROM Adherents a
        JOIN Utilisateurs u ON a.user_id = u.id
        LEFT JOIN Emprunts em ON a.id = em.adherent_id
        WHERE u.role = 'lecteur'
        GROUP BY a.id
        ORDER BY u.nom, u.prenom
        """
        
        readers = self.db.execute_query(query)
        
        for reader in readers:
            cotisation = f"{reader[7]:.2f} €" if reader[7] else "0.00 €"
            self.readers_tree.insert('', 'end', values=(
                reader[0], reader[1], reader[2], reader[3], reader[4],
                reader[5], reader[6], cotisation
            ))
    
    def search_readers(self):
        """Search readers"""
        search_term = self.reader_search_tab_var.get().strip()
        
        if not search_term:
            self.refresh_readers()
            return
        
        # Clear tree
        for item in self.readers_tree.get_children():
            self.readers_tree.delete(item)
        
        # Search query
        query = """
        SELECT a.id, u.nom, u.prenom, u.email, a.telephone, 
               a.date_inscription,
               COUNT(CASE WHEN em.statut = 'en_cours' THEN 1 END) as prets_actifs,
               a.cotisation
        FROM Adherents a
        JOIN Utilisateurs u ON a.user_id = u.id
        LEFT JOIN Emprunts em ON a.id = em.adherent_id
        WHERE u.role = 'lecteur'
          AND (u.nom LIKE ? OR u.prenom LIKE ? OR u.email LIKE ? OR a.telephone LIKE ?)
        GROUP BY a.id
        ORDER BY u.nom, u.prenom
        """
        
        search_pattern = f"%{search_term}%"
        readers = self.db.execute_query(query, (search_pattern, search_pattern, 
                                               search_pattern, search_pattern))
        
        for reader in readers:
            cotisation = f"{reader[7]:.2f} €" if reader[7] else "0.00 €"
            self.readers_tree.insert('', 'end', values=(
                reader[0], reader[1], reader[2], reader[3], reader[4],
                reader[5], reader[6], cotisation
            ))
    
    def view_reader_history(self):
        """View reader's loan history"""
        selection = self.readers_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un lecteur")
            return
        
        reader_id = self.readers_tree.item(selection[0])['values'][0]
        reader_name = f"{self.readers_tree.item(selection[0])['values'][2]} {self.readers_tree.item(selection[0])['values'][1]}"
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Historique - {reader_name}")
        dialog.geometry("900x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Get reader details
        query = """
        SELECT u.email, a.telephone, a.date_inscription, a.cotisation,
               COUNT(em.id) as total_prets,
               COUNT(CASE WHEN em.statut = 'en_cours' THEN 1 END) as prets_actifs,
               COUNT(CASE WHEN em.statut = 'en_cours' AND date(em.date_retour_prevue) < date('now') 
                    THEN 1 END) as retards
        FROM Adherents a
        JOIN Utilisateurs u ON a.user_id = u.id
        LEFT JOIN Emprunts em ON a.id = em.adherent_id
        WHERE a.id = ?
        """
        
        details = self.db.execute_query(query, (reader_id,))[0]
        
        # Display reader info
        info_frame = ttk.Frame(dialog)
        info_frame.pack(fill='x', padx=20, pady=20)
        
        info_text = f"👤 {reader_name}\n"
        info_text += f"📧 {details[0]} | 📞 {details[1] or 'Non renseigné'}\n"
        info_text += f"📅 Inscrit depuis: {details[2]}\n"
        info_text += f"📊 Statistiques: {details[4]} prêts total | {details[5]} actifs | {details[6]} retards\n"
        info_text += f"💶 Cotisation: {details[3]:.2f} €"
        
        ttk.Label(info_frame, text=info_text, justify='left',
                 font=('Arial', 11)).pack()
        
        # Loan history
        history_frame = ttk.LabelFrame(dialog, text="Historique des Prêts", padding=10)
        history_frame.pack(expand=True, fill='both', padx=20, pady=(0, 20))
        
        # Treeview for history
        tree_frame = ttk.Frame(history_frame)
        tree_frame.pack(expand=True, fill='both')
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('Date', 'Ouvrage', 'Exemplaire', 'Retour Prévu', 'Retour Effectif', 'Statut', 'Retard')
        history_tree = ttk.Treeview(tree_frame, columns=columns, 
                                   show='headings', 
                                   yscrollcommand=v_scroll.set,
                                   height=12)
        
        col_widths = [100, 250, 100, 100, 100, 100, 80]
        for col, width in zip(columns, col_widths):
            history_tree.heading(col, text=col)
            history_tree.column(col, width=width)
        
        history_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=history_tree.yview)
        
        # Get loan history
        history_query = """
        SELECT em.date_emprunt, o.titre, ex.code_barre, 
               em.date_retour_prevue, em.date_retour_effective, em.statut,
               CASE 
                   WHEN em.statut = 'en_cours' AND date(em.date_retour_prevue) < date('now')
                   THEN julianday('now') - julianday(em.date_retour_prevue)
                   WHEN em.statut = 'retourne' AND date(em.date_retour_prevue) < date(em.date_retour_effective)
                   THEN julianday(em.date_retour_effective) - julianday(em.date_retour_prevue)
                   ELSE 0
               END as retard
        FROM Emprunts em
        JOIN Exemplaires ex ON em.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE em.adherent_id = ?
        ORDER BY em.date_emprunt DESC
        """
        
        history = self.db.execute_query(history_query, (reader_id,))
        
        for loan in history:
            retard = int(loan[6]) if loan[6] else 0
            retard_display = f"{retard}j" if retard > 0 else ""
            
            history_tree.insert('', 'end', values=(
                loan[0], loan[1], loan[2], loan[3], loan[4] or '', loan[5], retard_display
            ))
    
    def create_reservations_tab(self, notebook):
        """Create reservations management tab"""
        reservations_frame = ttk.Frame(notebook)
        notebook.add(reservations_frame, text="📝 Réservations")
        
        # Top buttons frame
        btn_frame = ttk.Frame(reservations_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Nouvelle Réservation", 
                  command=self.new_reservation).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Valider Réservation", 
                  command=self.validate_reservation).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Annuler Réservation", 
                  command=self.cancel_reservation).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Actualiser", 
                  command=self.refresh_reservations).pack(side='left', padx=5)
        
        # Reservations treeview
        tree_frame = ttk.Frame(reservations_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ID', 'Lecteur', 'Ouvrage', 'Date Réservation', 'Statut', 'Priorité')
        self.reservations_tree = ttk.Treeview(tree_frame, columns=columns, 
                                             show='headings', 
                                             yscrollcommand=v_scroll.set,
                                             xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [50, 150, 250, 120, 100, 80]
        for col, width in zip(columns, col_widths):
            self.reservations_tree.heading(col, text=col)
            self.reservations_tree.column(col, width=width, minwidth=50)
        
        self.reservations_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.reservations_tree.yview)
        h_scroll.config(command=self.reservations_tree.xview)
        
        # Load reservations
        self.refresh_reservations()
    
    def refresh_reservations(self):
        """Refresh reservations list"""
        # Clear tree
        for item in self.reservations_tree.get_children():
            self.reservations_tree.delete(item)
        
        # Query reservations
        query = """
        SELECT r.id, 
               u.prenom || ' ' || u.nom as lecteur,
               o.titre as ouvrage,
               r.date_reservation,
               r.statut,
               (SELECT COUNT(*) FROM Reservations r2 
                WHERE r2.ouvrage_isbn = r.ouvrage_isbn 
                  AND r2.date_reservation < r.date_reservation 
                  AND r2.statut = 'en_attente') + 1 as priorite
        FROM Reservations r
        JOIN Adherents a ON r.adherent_id = a.id
        JOIN Utilisateurs u ON a.user_id = u.id
        JOIN Ouvrages o ON r.ouvrage_isbn = o.isbn
        WHERE r.statut = 'en_attente'
        ORDER BY r.date_reservation
        """
        
        reservations = self.db.execute_query(query)
        
        for res in reservations:
            self.reservations_tree.insert('', 'end', values=(
                res[0], res[1], res[2], res[3], res[4], res[5]
            ))
    
    def new_reservation(self):
        """Create new reservation dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Nouvelle Réservation")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Search unavailable books (books with no available exemplars)
        search_frame = ttk.Frame(dialog)
        search_frame.pack(fill='x', padx=20, pady=(20, 10))
        
        ttk.Label(search_frame, text="Rechercher livre indisponible:").pack(side='left', padx=5)
        self.reservation_search = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.reservation_search, width=30)
        search_entry.pack(side='left', padx=5)
        ttk.Button(search_frame, text="Rechercher", 
                  command=lambda: self.search_unavailable_books(dialog)).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_unavailable_books(dialog))
        
        # Unavailable books tree
        tree_frame = ttk.Frame(dialog)
        tree_frame.pack(expand=True, fill='both', padx=20, pady=10)
        
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        columns = ('ISBN', 'Titre', 'Auteur', 'Exemplaires', 'Réservations')
        self.unavailable_books_tree = ttk.Treeview(tree_frame, columns=columns, 
                                                  show='headings', 
                                                  yscrollcommand=v_scroll.set,
                                                  height=6)
        
        for col in columns:
            self.unavailable_books_tree.heading(col, text=col)
            self.unavailable_books_tree.column(col, width=150)
        
        self.unavailable_books_tree.pack(expand=True, fill='both', side='left')
        v_scroll.config(command=self.unavailable_books_tree.yview)
        
        # Load unavailable books initially
        self.load_unavailable_books()
        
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
        
        self.selected_res_reader_id = None
        self.selected_res_reader_var = tk.StringVar()
        
        reader_combo = ttk.Combobox(reader_frame, textvariable=self.selected_res_reader_var,
                                   values=list(reader_dict.keys()),
                                   state='readonly', width=40)
        reader_combo.pack(side='left', padx=5)
        
        def on_reader_select(event):
            selected = reader_combo.get()
            if selected in reader_dict:
                self.selected_res_reader_id = reader_dict[selected]
        
        reader_combo.bind('<<ComboboxSelected>>', on_reader_select)
        
        def create_reservation():
            """Create new reservation"""
            # Get selected book
            selection = self.unavailable_books_tree.selection()
            if not selection:
                messagebox.showerror("Erreur", "Veuillez sélectionner un livre")
                return
            
            if not self.selected_res_reader_id:
                messagebox.showerror("Erreur", "Veuillez sélectionner un lecteur")
                return
            
            isbn = self.unavailable_books_tree.item(selection[0])['values'][0]
            titre = self.unavailable_books_tree.item(selection[0])['values'][1]
            
            # Check if reader already has a reservation for this book
            check_query = """
            SELECT COUNT(*) FROM Reservations 
            WHERE adherent_id = ? AND ouvrage_isbn = ? AND statut = 'en_attente'
            """
            existing = self.db.execute_query(check_query, (self.selected_res_reader_id, isbn))[0][0]
            
            if existing > 0:
                messagebox.showerror("Erreur", "Ce lecteur a déjà une réservation pour ce livre")
                return
            
            # Create reservation
            today = datetime.now().strftime('%Y-%m-%d')
            
            insert_query = """
            INSERT INTO Reservations (ouvrage_isbn, adherent_id, date_reservation, statut)
            VALUES (?, ?, ?, 'en_attente')
            """
            
            try:
                self.db.execute_query(insert_query, (isbn, self.selected_res_reader_id, today))
                
                messagebox.showinfo("Succès", f"Réservation créée pour '{titre}'")
                self.refresh_reservations()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la réservation: {str(e)}")
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Créer Réservation", command=create_reservation).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Annuler", command=dialog.destroy).pack(side='left', padx=10)
    
    def load_unavailable_books(self):
        """Load unavailable books for reservation"""
        # Clear tree
        for item in self.unavailable_books_tree.get_children():
            self.unavailable_books_tree.delete(item)
        
        # Query unavailable books (no available exemplars)
        query = """
        SELECT o.isbn, o.titre, o.auteur,
               COUNT(DISTINCT ex.id) as exemplaires,
               COUNT(DISTINCT r.id) as reservations
        FROM Ouvrages o
        JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        LEFT JOIN Reservations r ON o.isbn = r.ouvrage_isbn AND r.statut = 'en_attente'
        WHERE o.disponible = 0 OR (
            SELECT COUNT(*) FROM Exemplaires ex2
            LEFT JOIN Emprunts e2 ON ex2.id = e2.exemplaire_id AND e2.statut = 'en_cours'
            WHERE ex2.ouvrage_isbn = o.isbn AND e2.id IS NULL
        ) = 0
        GROUP BY o.isbn
        HAVING exemplaires > 0
        ORDER BY o.titre
        """
        
        books = self.db.execute_query(query)
        
        for book in books:
            self.unavailable_books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4]
            ))
    
    def search_unavailable_books(self, dialog):
        """Search unavailable books"""
        search_term = self.reservation_search.get().strip()
        
        if not search_term:
            self.load_unavailable_books()
            return
        
        # Clear tree
        for item in self.unavailable_books_tree.get_children():
            self.unavailable_books_tree.delete(item)
        
        # Search query
        query = """
        SELECT o.isbn, o.titre, o.auteur,
               COUNT(DISTINCT ex.id) as exemplaires,
               COUNT(DISTINCT r.id) as reservations
        FROM Ouvrages o
        JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        LEFT JOIN Reservations r ON o.isbn = r.ouvrage_isbn AND r.statut = 'en_attente'
        WHERE (o.disponible = 0 OR (
            SELECT COUNT(*) FROM Exemplaires ex2
            LEFT JOIN Emprunts e2 ON ex2.id = e2.exemplaire_id AND e2.statut = 'en_cours'
            WHERE ex2.ouvrage_isbn = o.isbn AND e2.id IS NULL
        ) = 0)
          AND (o.titre LIKE ? OR o.auteur LIKE ?)
        GROUP BY o.isbn
        HAVING exemplaires > 0
        ORDER BY o.titre
        """
        
        search_pattern = f"%{search_term}%"
        books = self.db.execute_query(query, (search_pattern, search_pattern))
        
        for book in books:
            self.unavailable_books_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4]
            ))
    
    def validate_reservation(self):
        """Validate a reservation (convert to loan when book available)"""
        selection = self.reservations_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner une réservation")
            return
        
        reservation_id = self.reservations_tree.item(selection[0])['values'][0]
        ouvrage = self.reservations_tree.item(selection[0])['values'][2]
        
        # Check if book is now available
        # Get book ISBN from reservation
        query = """
        SELECT r.ouvrage_isbn, r.adherent_id,
               (SELECT COUNT(*) FROM Exemplaires ex
                LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
                WHERE ex.ouvrage_isbn = r.ouvrage_isbn AND e.id IS NULL) as disponibles
        FROM Reservations r
        WHERE r.id = ?
        """
        
        res_info = self.db.execute_query(query, (reservation_id,))[0]
        isbn = res_info[0]
        adherent_id = res_info[1]
        disponibles = res_info[2]
        
        if disponibles == 0:
            messagebox.showinfo("Information", 
                              f"L'ouvrage '{ouvrage}' n'est toujours pas disponible")
            return
        
        # Get available exemplar
        query = """
        SELECT ex.id 
        FROM Exemplaires ex
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        WHERE ex.ouvrage_isbn = ? AND e.id IS NULL
        LIMIT 1
        """
        exemplar = self.db.execute_query(query, (isbn,))[0][0]
        
        # Create loan
        today = datetime.now().strftime('%Y-%m-%d')
        return_date = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d')
        
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            
            # Create loan
            insert_loan = """
            INSERT INTO Emprunts (exemplaire_id, adherent_id, date_emprunt, 
                                 date_retour_prevue, statut)
            VALUES (?, ?, ?, ?, 'en_cours')
            """
            cursor.execute(insert_loan, (exemplar, adherent_id, today, return_date))
            
            # Update reservation status
            update_res = "UPDATE Reservations SET statut = 'honoree' WHERE id = ?"
            cursor.execute(update_res, (reservation_id,))
            
            # Update book availability
            update_book = """
            UPDATE Ouvrages 
            SET disponible = CASE 
                WHEN (SELECT COUNT(*) FROM Exemplaires ex2
                      LEFT JOIN Emprunts e2 ON ex2.id = e2.exemplaire_id AND e2.statut = 'en_cours'
                      WHERE ex2.ouvrage_isbn = ? AND e2.id IS NULL) > 0 
                THEN 1 ELSE 0 END
            WHERE isbn = ?
            """
            cursor.execute(update_book, (isbn, isbn))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", 
                              f"Réservation validée!\n"
                              f"Prêt créé pour {return_date}")
            self.refresh_reservations()
            self.refresh_loans()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la validation: {str(e)}")
    
    def cancel_reservation(self):
        """Cancel a reservation"""
        selection = self.reservations_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner une réservation")
            return
        
        reservation_id = self.reservations_tree.item(selection[0])['values'][0]
        lecteur = self.reservations_tree.item(selection[0])['values'][1]
        ouvrage = self.reservations_tree.item(selection[0])['values'][2]
        
        if messagebox.askyesno("Confirmation", 
                              f"Annuler la réservation de {lecteur} pour '{ouvrage}'?"):
            try:
                update_query = "UPDATE Reservations SET statut = 'annulee' WHERE id = ?"
                self.db.execute_query(update_query, (reservation_id,))
                
                messagebox.showinfo("Succès", "Réservation annulée")
                self.refresh_reservations()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'annulation: {str(e)}")
    
    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def logout(self):
        """Logout and return to login screen"""
        self.auth.logout()
        from app.gui import LibraryApp
        LibraryApp(self.root)