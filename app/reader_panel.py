import tkinter as tk
from tkinter import ttk, messagebox
from app.database import Database
from datetime import datetime

class ReaderPanel:
    def __init__(self, root, auth):
        self.root = root
        self.auth = auth
        self.db = Database()
        self.user = auth.get_current_user()
        
        # Get adherent ID
        query = "SELECT id FROM Adherents WHERE user_id = ?"
        result = self.db.execute_query(query, (self.user['id'],))
        self.adherent_id = result[0][0] if result else None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup reader interface"""
        self.clear_window()
        
        # Title bar
        title_frame = tk.Frame(self.root, bg="#2ecc71", height=60)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)
        
        ttk.Label(title_frame, text=f"Lecteur - {self.user['prenom']} {self.user['nom']}",
                 style='Title.TLabel', foreground='white', background="#2ecc71").pack(side='left', padx=20)
        
        # Logout button
        logout_btn = ttk.Button(title_frame, text="Déconnexion", 
                               command=self.logout)
        logout_btn.pack(side='right', padx=20)
        
        # User info button
        info_btn = ttk.Button(title_frame, text="Mon Compte", 
                             command=self.show_account_info)
        info_btn.pack(side='right', padx=10)
        
        # Main container with notebook (tabs)
        main_container = tk.Frame(self.root)
        main_container.pack(expand=True, fill='both', padx=10, pady=10)
        
        notebook = ttk.Notebook(main_container)
        notebook.pack(expand=True, fill='both')
        
        # Create tabs
        self.create_catalog_tab(notebook)
        self.create_my_loans_tab(notebook)
        self.create_reservations_tab(notebook)
    
    def create_catalog_tab(self, notebook):
        """Create catalog tab for readers"""
        catalog_frame = ttk.Frame(notebook)
        notebook.add(catalog_frame, text="📚 Catalogue")
        
        # Search frame
        search_frame = ttk.Frame(catalog_frame)
        search_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(search_frame, text="Rechercher:").pack(side='left', padx=5)
        
        self.catalog_search_type = tk.StringVar(value='titre')
        type_combo = ttk.Combobox(search_frame, textvariable=self.catalog_search_type,
                                 values=['titre', 'auteur', 'isbn', 'categorie', 'editeur'],
                                 width=12, state='readonly')
        type_combo.pack(side='left', padx=5)
        
        self.catalog_search_term = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.catalog_search_term, width=30)
        search_entry.pack(side='left', padx=5)
        
        ttk.Button(search_frame, text="Rechercher", 
                  command=self.search_catalog).pack(side='left', padx=5)
        search_entry.bind('<Return>', lambda e: self.search_catalog())
        
        # Availability filter
        ttk.Label(search_frame, text="Filtrer:").pack(side='left', padx=(20, 5))
        self.catalog_filter = tk.StringVar(value='tous')
        filter_combo = ttk.Combobox(search_frame, textvariable=self.catalog_filter,
                                   values=['tous', 'disponible', 'indisponible'],
                                   width=12, state='readonly')
        filter_combo.pack(side='left', padx=5)
        
        # Catalog treeview
        tree_frame = ttk.Frame(catalog_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('ISBN', 'Titre', 'Auteur', 'Éditeur', 'Année', 'Catégorie', 
                  'Disponible', 'Exemplaires', 'Réservations')
        self.catalog_tree = ttk.Treeview(tree_frame, columns=columns, 
                                        show='headings', 
                                        yscrollcommand=v_scroll.set,
                                        xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [120, 250, 150, 150, 80, 100, 100, 100, 100]
        for col, width in zip(columns, col_widths):
            self.catalog_tree.heading(col, text=col)
            self.catalog_tree.column(col, width=width, minwidth=50)
        
        self.catalog_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.catalog_tree.yview)
        h_scroll.config(command=self.catalog_tree.xview)
        
        # Double-click to view details
        self.catalog_tree.bind('<Double-1>', self.view_book_details)
        
        # Action buttons frame
        action_frame = ttk.Frame(catalog_frame)
        action_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(action_frame, text="Voir Détails", 
                  command=self.view_book_details).pack(side='left', padx=5)
        ttk.Button(action_frame, text="Réserver", 
                  command=self.make_reservation).pack(side='left', padx=5)
        ttk.Button(action_frame, text="Actualiser", 
                  command=self.refresh_catalog).pack(side='left', padx=5)
        
        # Load catalog initially
        self.refresh_catalog()
    
    def refresh_catalog(self):
        """Refresh catalog"""
        # Clear tree
        for item in self.catalog_tree.get_children():
            self.catalog_tree.delete(item)
        
        # Query books with detailed info
        query = """
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(DISTINCT ex.id) as exemplaires,
               COUNT(DISTINCT r.id) as reservations
        FROM Ouvrages o
        LEFT JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Reservations r ON o.isbn = r.ouvrage_isbn AND r.statut = 'en_attente'
        GROUP BY o.isbn
        ORDER BY o.titre
        """
        
        books = self.db.execute_query(query)
        
        for book in books:
            disponible = "✅ Disponible" if book[6] else "❌ Indisponible"
            self.catalog_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7], book[8]
            ))
    
    def search_catalog(self):
        """Search catalog"""
        search_term = self.catalog_search_term.get().strip()
        search_type = self.catalog_search_type.get()
        filter_type = self.catalog_filter.get()
        
        # Clear tree
        for item in self.catalog_tree.get_children():
            self.catalog_tree.delete(item)
        
        # Base query
        base_query = """
        SELECT o.isbn, o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(DISTINCT ex.id) as exemplaires,
               COUNT(DISTINCT r.id) as reservations
        FROM Ouvrages o
        LEFT JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Reservations r ON o.isbn = r.ouvrage_isbn AND r.statut = 'en_attente'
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
        
        if filter_type == 'disponible':
            conditions.append("o.disponible = 1")
        elif filter_type == 'indisponible':
            conditions.append("o.disponible = 0")
        
        # Combine conditions
        if conditions:
            base_query += " WHERE " + " AND ".join(conditions)
        
        base_query += " GROUP BY o.isbn ORDER BY o.titre"
        
        books = self.db.execute_query(base_query, tuple(params))
        
        for book in books:
            disponible = "✅ Disponible" if book[6] else "❌ Indisponible"
            self.catalog_tree.insert('', 'end', values=(
                book[0], book[1], book[2], book[3], book[4], book[5],
                disponible, book[7], book[8]
            ))
    
    def view_book_details(self, event=None):
        """View detailed book information"""
        selection = self.catalog_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un ouvrage")
            return
        
        isbn = self.catalog_tree.item(selection[0])['values'][0]
        titre = self.catalog_tree.item(selection[0])['values'][1]
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Détails - {titre}")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Get detailed book information
        query = """
        SELECT o.titre, o.auteur, o.editeur, o.annee, o.categorie, o.disponible,
               COUNT(DISTINCT ex.id) as exemplaires_total,
               COUNT(DISTINCT ex2.id) as exemplaires_disponibles,
               COUNT(DISTINCT r.id) as reservations,
               GROUP_CONCAT(DISTINCT ex3.etat) as etats_exemplaires
        FROM Ouvrages o
        LEFT JOIN Exemplaires ex ON o.isbn = ex.ouvrage_isbn
        LEFT JOIN Exemplaires ex2 ON o.isbn = ex2.ouvrage_isbn 
            AND ex2.id NOT IN (
                SELECT exemplaire_id FROM Emprunts WHERE statut = 'en_cours'
            )
        LEFT JOIN Reservations r ON o.isbn = r.ouvrage_isbn AND r.statut = 'en_attente'
        LEFT JOIN Exemplaires ex3 ON o.isbn = ex3.ouvrage_isbn
        WHERE o.isbn = ?
        GROUP BY o.isbn
        """
        
        book = self.db.execute_query(query, (isbn,))[0]
        
        # Display book info
        info_text = f"📖 {book[0]}\n\n"
        info_text += f"👤 Auteur: {book[1]}\n"
        info_text += f"🏢 Éditeur: {book[2]}\n"
        info_text += f"📅 Année: {book[3] or 'Non spécifiée'}\n"
        info_text += f"🏷️  Catégorie: {book[4] or 'Non catégorisé'}\n"
        info_text += f"📊 Exemplaires: {book[6]} total, {book[7]} disponibles\n"
        info_text += f"📝 Réservations en attente: {book[8]}\n"
        
        if book[5]:
            info_text += f"📚 Statut: ✅ DISPONIBLE\n"
        else:
            info_text += f"📚 Statut: ❌ INDISPONIBLE\n"
        
        if book[9]:
            etats = book[9].split(',')
            etats_count = {}
            for etat in etats:
                etats_count[etat] = etats_count.get(etat, 0) + 1
            
            info_text += f"\n📋 État des exemplaires:\n"
            for etat, count in etats_count.items():
                info_text += f"  - {etat}: {count}\n"
        
        ttk.Label(dialog, text=info_text, justify='left',
                 font=('Arial', 11)).pack(padx=20, pady=20)
        
        # Check if user has already reserved this book
        check_res_query = """
        SELECT COUNT(*) FROM Reservations 
        WHERE adherent_id = ? AND ouvrage_isbn = ? AND statut = 'en_attente'
        """
        has_reservation = self.db.execute_query(check_res_query, (self.adherent_id, isbn))[0][0]
        
        # Action buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        if book[5]:  # If available
            ttk.Button(btn_frame, text="Demander l'emprunt", 
                      command=lambda: self.request_loan(isbn, titre, dialog)).pack(side='left', padx=10)
        else:
            if has_reservation > 0:
                ttk.Button(btn_frame, text="✅ Déjà réservé", 
                          state='disabled').pack(side='left', padx=10)
            else:
                ttk.Button(btn_frame, text="Réserver", 
                          command=lambda: self.make_reservation_from_details(isbn, titre, dialog)).pack(side='left', padx=10)
        
        ttk.Button(btn_frame, text="Fermer", 
                  command=dialog.destroy).pack(side='left', padx=10)
    
    def request_loan(self, isbn, titre, dialog):
        """Request a loan (creates a reservation that librarian will process)"""
        # In a real system, this would notify the librarian
        # For now, we'll create a reservation that the librarian can convert to a loan
        
        # Check if book is still available
        query = """
        SELECT COUNT(*) FROM Exemplaires ex
        LEFT JOIN Emprunts e ON ex.id = e.exemplaire_id AND e.statut = 'en_cours'
        WHERE ex.ouvrage_isbn = ? AND e.id IS NULL
        """
        disponibles = self.db.execute_query(query, (isbn,))[0][0]
        
        if disponibles == 0:
            messagebox.showinfo("Information", 
                              f"L'ouvrage '{titre}' n'est plus disponible.\n"
                              f"Souhaitez-vous le réserver?")
            self.make_reservation_from_details(isbn, titre, dialog)
            return
        
        # Check if reader already has too many active loans
        query = """
        SELECT COUNT(*) FROM Emprunts 
        WHERE adherent_id = ? AND statut = 'en_cours'
        """
        active_loans = self.db.execute_query(query, (self.adherent_id,))[0][0]
        
        if active_loans >= 5:
            messagebox.showerror("Limite atteinte", 
                               f"Vous avez déjà {active_loans} prêts actifs.\n"
                               f"La limite est de 5 prêts simultanés.")
            return
        
        # Create a "demande d'emprunt" reservation
        today = datetime.now().strftime('%Y-%m-%d')
        
        insert_query = """
        INSERT INTO Reservations (ouvrage_isbn, adherent_id, date_reservation, statut)
        VALUES (?, ?, ?, 'demande_emprunt')
        """
        
        try:
            self.db.execute_query(insert_query, (isbn, self.adherent_id, today))
            
            messagebox.showinfo("Demande envoyée", 
                              f"Votre demande d'emprunt pour '{titre}' a été envoyée.\n"
                              f"Le bibliothécaire la traitera prochainement.")
            dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la demande: {str(e)}")
    
    def make_reservation(self):
        """Make a reservation from catalog"""
        selection = self.catalog_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner un ouvrage")
            return
        
        isbn = self.catalog_tree.item(selection[0])['values'][0]
        titre = self.catalog_tree.item(selection[0])['values'][1]
        disponible = self.catalog_tree.item(selection[0])['values'][6]
        
        if "✅" in disponible:
            messagebox.showinfo("Information", 
                              f"L'ouvrage '{titre}' est disponible.\n"
                              f"Veuillez contacter le bibliothécaire pour l'emprunt.")
            return
        
        self.make_reservation_from_details(isbn, titre, None)
    
    def make_reservation_from_details(self, isbn, titre, dialog=None):
        """Make a reservation from details dialog"""
        # Check if already reserved
        check_query = """
        SELECT COUNT(*) FROM Reservations 
        WHERE adherent_id = ? AND ouvrage_isbn = ? AND statut = 'en_attente'
        """
        existing = self.db.execute_query(check_query, (self.adherent_id, isbn))[0][0]
        
        if existing > 0:
            messagebox.showinfo("Information", 
                              f"Vous avez déjà réservé '{titre}'.")
            if dialog:
                dialog.destroy()
            return
        
        # Create reservation
        today = datetime.now().strftime('%Y-%m-%d')
        
        insert_query = """
        INSERT INTO Reservations (ouvrage_isbn, adherent_id, date_reservation, statut)
        VALUES (?, ?, ?, 'en_attente')
        """
        
        try:
            self.db.execute_query(insert_query, (isbn, self.adherent_id, today))
            
            messagebox.showinfo("Succès", 
                              f"Réservation créée pour '{titre}'.\n"
                              f"Vous serez notifié quand il sera disponible.")
            
            if dialog:
                dialog.destroy()
            
            # Refresh catalog to show updated reservation count
            self.refresh_catalog()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la réservation: {str(e)}")
    
    def create_my_loans_tab(self, notebook):
        """Create my loans tab"""
        loans_frame = ttk.Frame(notebook)
        notebook.add(loans_frame, text="📋 Mes Prêts")
        
        # Summary frame
        summary_frame = ttk.Frame(loans_frame)
        summary_frame.pack(fill='x', padx=10, pady=10)
        
        # Get loan statistics
        query = """
        SELECT 
            COUNT(CASE WHEN statut = 'en_cours' THEN 1 END) as prets_actifs,
            COUNT(CASE WHEN statut = 'en_cours' AND date(date_retour_prevue) < date('now') 
                  THEN 1 END) as retards,
            COUNT(CASE WHEN statut = 'retourne' THEN 1 END) as prets_termines,
            (SELECT cotisation FROM Adherents WHERE id = ?) as cotisation
        FROM Emprunts
        WHERE adherent_id = ?
        """
        
        stats = self.db.execute_query(query, (self.adherent_id, self.adherent_id))[0]
        
        summary_text = f"📊 Mes Statistiques\n"
        summary_text += f"Prêts actifs: {stats[0]}\n"
        summary_text += f"Prêts en retard: {stats[1]}\n"
        summary_text += f"Prêts terminés: {stats[2]}\n"
        summary_text += f"Cotisation: {stats[3]:.2f} €"
        
        ttk.Label(summary_frame, text=summary_text, justify='left',
                 font=('Arial', 11)).pack()
        
        # Filter frame
        filter_frame = ttk.Frame(loans_frame)
        filter_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Filtrer:").pack(side='left', padx=5)
        
        self.my_loan_filter = tk.StringVar(value='en_cours')
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.my_loan_filter,
                                   values=['tous', 'en_cours', 'en_retard', 'retourne'],
                                   width=12, state='readonly')
        filter_combo.pack(side='left', padx=5)
        ttk.Button(filter_frame, text="Filtrer", 
                  command=self.filter_my_loans).pack(side='left', padx=5)
        
        # Loans treeview
        tree_frame = ttk.Frame(loans_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('Ouvrage', 'Exemplaire', 'Date Emprunt', 'Retour Prévu', 
                  'Retour Effectif', 'Statut', 'Jours Restants')
        self.my_loans_tree = ttk.Treeview(tree_frame, columns=columns, 
                                         show='headings', 
                                         yscrollcommand=v_scroll.set,
                                         xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [250, 100, 100, 100, 100, 100, 100]
        for col, width in zip(columns, col_widths):
            self.my_loans_tree.heading(col, text=col)
            self.my_loans_tree.column(col, width=width, minwidth=50)
        
        self.my_loans_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.my_loans_tree.yview)
        h_scroll.config(command=self.my_loans_tree.xview)
        
        # Load loans
        self.filter_my_loans()
    
    def filter_my_loans(self):
        """Filter reader's loans"""
        filter_type = self.my_loan_filter.get()
        
        # Clear tree
        for item in self.my_loans_tree.get_children():
            self.my_loans_tree.delete(item)
        
        # Base query
        base_query = """
        SELECT o.titre, ex.code_barre, e.date_emprunt, 
               e.date_retour_prevue, e.date_retour_effective, e.statut,
               CASE 
                   WHEN e.statut = 'en_cours' 
                   THEN julianday(e.date_retour_prevue) - julianday('now')
                   ELSE NULL
               END as jours_restants
        FROM Emprunts e
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE e.adherent_id = ?
        """
        
        # Add filter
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
        
        loans = self.db.execute_query(query, (self.adherent_id,))
        
        for loan in loans:
            # Format status
            statut = loan[5]
            jours_restants = int(loan[6]) if loan[6] else None
            
            if statut == 'en_cours':
                if jours_restants is not None and jours_restants < 0:
                    statut_display = f"RETARD ({abs(jours_restants)}j)"
                    jours_display = f"-{abs(jours_restants)}j"
                elif jours_restants is not None:
                    statut_display = "EN COURS"
                    jours_display = f"{jours_restants}j"
                else:
                    statut_display = "EN COURS"
                    jours_display = "?"
            else:
                statut_display = "RETOURNÉ"
                jours_display = ""
            
            self.my_loans_tree.insert('', 'end', values=(
                loan[0], loan[1], loan[2], loan[3], loan[4] or '',
                statut_display, jours_display
            ))
    
    def create_reservations_tab(self, notebook):
        """Create my reservations tab"""
        reservations_frame = ttk.Frame(notebook)
        notebook.add(reservations_frame, text="📝 Mes Réservations")
        
        # Reservations treeview
        tree_frame = ttk.Frame(reservations_frame)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(tree_frame)
        v_scroll.pack(side='right', fill='y')
        
        h_scroll = ttk.Scrollbar(tree_frame, orient='horizontal')
        h_scroll.pack(side='bottom', fill='x')
        
        # Treeview
        columns = ('Ouvrage', 'Date Réservation', 'Statut', 'Priorité', 'Position')
        self.my_reservations_tree = ttk.Treeview(tree_frame, columns=columns, 
                                                show='headings', 
                                                yscrollcommand=v_scroll.set,
                                                xscrollcommand=h_scroll.set)
        
        # Configure columns
        col_widths = [300, 120, 100, 80, 80]
        for col, width in zip(columns, col_widths):
            self.my_reservations_tree.heading(col, text=col)
            self.my_reservations_tree.column(col, width=width, minwidth=50)
        
        self.my_reservations_tree.pack(expand=True, fill='both')
        
        # Configure scrollbars
        v_scroll.config(command=self.my_reservations_tree.yview)
        h_scroll.config(command=self.my_reservations_tree.xview)
        
        # Action buttons
        action_frame = ttk.Frame(reservations_frame)
        action_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(action_frame, text="Annuler Réservation", 
                  command=self.cancel_my_reservation).pack(side='left', padx=5)
        ttk.Button(action_frame, text="Actualiser", 
                  command=self.refresh_my_reservations).pack(side='left', padx=5)
        
        # Load reservations
        self.refresh_my_reservations()
    
    def refresh_my_reservations(self):
        """Refresh reader's reservations"""
        # Clear tree
        for item in self.my_reservations_tree.get_children():
            self.my_reservations_tree.delete(item)
        
        # Query reservations
        query = """
        SELECT o.titre, r.date_reservation, r.statut,
               (SELECT COUNT(*) FROM Reservations r2 
                WHERE r2.ouvrage_isbn = r.ouvrage_isbn 
                  AND r2.date_reservation < r.date_reservation 
                  AND r2.statut = 'en_attente') + 1 as priorite,
               (SELECT COUNT(*) FROM Reservations r3 
                WHERE r3.ouvrage_isbn = r.ouvrage_isbn 
                  AND r3.statut = 'en_attente') as total_reservations
        FROM Reservations r
        JOIN Ouvrages o ON r.ouvrage_isbn = o.isbn
        WHERE r.adherent_id = ? AND r.statut IN ('en_attente', 'demande_emprunt')
        ORDER BY r.date_reservation
        """
        
        reservations = self.db.execute_query(query, (self.adherent_id,))
        
        for res in reservations:
            statut = "En attente" if res[2] == 'en_attente' else "Demande d'emprunt"
            self.my_reservations_tree.insert('', 'end', values=(
                res[0], res[1], statut, res[3], f"{res[3]}/{res[4]}"
            ))
    
    def cancel_my_reservation(self):
        """Cancel reader's reservation"""
        selection = self.my_reservations_tree.selection()
        if not selection:
            messagebox.showwarning("Avertissement", "Veuillez sélectionner une réservation")
            return
        
        ouvrage = self.my_reservations_tree.item(selection[0])['values'][0]
        
        if messagebox.askyesno("Confirmation", 
                              f"Annuler votre réservation pour '{ouvrage}'?"):
            # Find reservation ID
            query = """
            SELECT r.id FROM Reservations r
            JOIN Ouvrages o ON r.ouvrage_isbn = o.isbn
            WHERE r.adherent_id = ? AND o.titre = ? AND r.statut IN ('en_attente', 'demande_emprunt')
            """
            res_id = self.db.execute_query(query, (self.adherent_id, ouvrage))[0][0]
            
            try:
                update_query = "UPDATE Reservations SET statut = 'annulee' WHERE id = ?"
                self.db.execute_query(update_query, (res_id,))
                
                messagebox.showinfo("Succès", "Réservation annulée")
                self.refresh_my_reservations()
                self.refresh_catalog()  # Update reservation counts in catalog
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'annulation: {str(e)}")
    
    def show_account_info(self):
        """Show reader's account information"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Mon Compte")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Get detailed account info
        query = """
        SELECT u.nom, u.prenom, u.email, u.login,
               a.adresse, a.telephone, a.date_inscription, a.cotisation,
               COUNT(CASE WHEN e.statut = 'en_cours' THEN 1 END) as prets_actifs,
               COUNT(CASE WHEN e.statut = 'retourne' THEN 1 END) as prets_termines,
               COUNT(CASE WHEN r.statut = 'en_attente' THEN 1 END) as reservations
        FROM Utilisateurs u
        JOIN Adherents a ON u.id = a.user_id
        LEFT JOIN Emprunts e ON a.id = e.adherent_id
        LEFT JOIN Reservations r ON a.id = r.adherent_id
        WHERE u.id = ?
        GROUP BY u.id
        """
        
        account = self.db.execute_query(query, (self.user['id'],))[0]
        
        # Display account info
        info_text = f"👤 {account[1]} {account[0]}\n\n"
        info_text += f"📧 Email: {account[2]}\n"
        info_text += f"👤 Login: {account[3]}\n"
        info_text += f"🏠 Adresse: {account[4] or 'Non renseignée'}\n"
        info_text += f"📞 Téléphone: {account[5] or 'Non renseigné'}\n"
        info_text += f"📅 Inscrit depuis: {account[6]}\n"
        info_text += f"💶 Cotisation: {account[7]:.2f} €\n\n"
        
        info_text += f"📊 Statistiques:\n"
        info_text += f"  • Prêts actifs: {account[8]}\n"
        info_text += f"  • Prêts terminés: {account[9]}\n"
        info_text += f"  • Réservations en attente: {account[10]}\n"
        
        # Get recent activity
        activity_query = """
        SELECT 'Emprunt' as type, o.titre, e.date_emprunt, e.statut
        FROM Emprunts e
        JOIN Exemplaires ex ON e.exemplaire_id = ex.id
        JOIN Ouvrages o ON ex.ouvrage_isbn = o.isbn
        WHERE e.adherent_id = ?
        UNION ALL
        SELECT 'Réservation' as type, o.titre, r.date_reservation, r.statut
        FROM Reservations r
        JOIN Ouvrages o ON r.ouvrage_isbn = o.isbn
        WHERE r.adherent_id = ? AND r.statut IN ('en_attente', 'demande_emprunt')
        ORDER BY date_emprunt DESC
        LIMIT 10
        """
        
        activities = self.db.execute_query(activity_query, (self.adherent_id, self.adherent_id))
        
        info_text += f"\n📈 Activité récente:\n"
        for i, act in enumerate(activities[:5], 1):
            date_str = act[2].split()[0] if ' ' in str(act[2]) else act[2]
            info_text += f"  {i}. {act[0]} - {act[1]} ({date_str})\n"
        
        ttk.Label(dialog, text=info_text, justify='left',
                 font=('Arial', 11)).pack(padx=20, pady=20)
        
        # Action buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        def change_password():
            """Change password dialog"""
            pass_dialog = tk.Toplevel(dialog)
            pass_dialog.title("Changer le mot de passe")
            pass_dialog.geometry("400x300")
            pass_dialog.transient(dialog)
            pass_dialog.grab_set()
            
            ttk.Label(pass_dialog, text="Ancien mot de passe:").pack(pady=(20, 5))
            old_pass = ttk.Entry(pass_dialog, show="*", width=30)
            old_pass.pack(pady=(0, 10))
            
            ttk.Label(pass_dialog, text="Nouveau mot de passe:").pack(pady=5)
            new_pass = ttk.Entry(pass_dialog, show="*", width=30)
            new_pass.pack(pady=(0, 10))
            
            ttk.Label(pass_dialog, text="Confirmer nouveau mot de passe:").pack(pady=5)
            confirm_pass = ttk.Entry(pass_dialog, show="*", width=30)
            confirm_pass.pack(pady=(0, 20))
            
            def save_password():
                """Save new password"""
                from auth import AuthSystem
                auth = AuthSystem()
                
                # Verify old password
                success, msg = auth.login(self.user['username'], old_pass.get())
                if not success:
                    messagebox.showerror("Erreur", "Ancien mot de passe incorrect")
                    return
                
                # Verify new password
                if new_pass.get() != confirm_pass.get():
                    messagebox.showerror("Erreur", "Les nouveaux mots de passe ne correspondent pas")
                    return
                
                if len(new_pass.get()) < 6:
                    messagebox.showerror("Erreur", "Le mot de passe doit faire au moins 6 caractères")
                    return
                
                # Update password
                hashed = auth.hash_password(new_pass.get())
                update_query = "UPDATE Utilisateurs SET password = ? WHERE id = ?"
                self.db.execute_query(update_query, (hashed, self.user['id']))
                
                messagebox.showinfo("Succès", "Mot de passe changé avec succès")
                pass_dialog.destroy()
            
            ttk.Button(pass_dialog, text="Enregistrer", 
                      command=save_password).pack(pady=10)
            ttk.Button(pass_dialog, text="Annuler", 
                      command=pass_dialog.destroy).pack(pady=5)
            
            old_pass.focus()
        
        ttk.Button(btn_frame, text="Changer mot de passe", 
                  command=change_password).pack(side='left', padx=10)
        ttk.Button(btn_frame, text="Fermer", 
                  command=dialog.destroy).pack(side='left', padx=10)
    
    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def logout(self):
        """Logout and return to login screen"""
        self.auth.logout()
        from app.gui import LibraryApp
        LibraryApp(self.root)