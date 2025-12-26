import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from app.auth import AuthSystem
from app.admin_panel import AdminPanel
from app.librarian_panel import LibrarianPanel
from app.reader_panel import ReaderPanel
import getpass
import socket

class LibraryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Système de Gestion de Bibliothèque")
        self.root.geometry("900x700")
        
        # Make window responsive
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)
        
        # Set style
        self.setup_styles()
        
        # Initialize auth system
        self.auth = AuthSystem()
        
        # Show login screen
        self.show_login_screen()
    
    def setup_styles(self):
        """Configure application styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        self.bg_color = "#f0f0f0"
        self.primary_color = "#2c3e50"
        self.secondary_color = "#3498db"
        self.accent_color = "#e74c3c"
        
        # Configure styles
        style.configure('Title.TLabel', font=('Arial', 24, 'bold'), foreground=self.primary_color)
        style.configure('Heading.TLabel', font=('Arial', 16, 'bold'), foreground=self.secondary_color)
        style.configure('Normal.TLabel', font=('Arial', 12))
        style.configure('Primary.TButton', font=('Arial', 12, 'bold'), 
                       background=self.secondary_color, foreground='white')
        
        self.root.configure(bg=self.bg_color)
    
    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_login_screen(self):
        """Display login interface"""
        self.clear_window()
        
        # Main container
        main_frame = tk.Frame(self.root, bg=self.bg_color, padx=50, pady=50)
        main_frame.pack(expand=True, fill='both')
        
        # Title
        title_label = ttk.Label(main_frame, text="📚 Gestion de Bibliothèque", 
                               style='Title.TLabel')
        title_label.pack(pady=(0, 40))
        
        # Login frame
        login_frame = tk.Frame(main_frame, bg=self.bg_color)
        login_frame.pack(expand=True)
        
        # Username
        ttk.Label(login_frame, text="Nom d'utilisateur:", 
                 style='Normal.TLabel').grid(row=0, column=0, padx=10, pady=10, sticky='w')
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(login_frame, textvariable=self.username_var, 
                                  font=('Arial', 12), width=30)
        username_entry.grid(row=0, column=1, padx=10, pady=10)
        
        # Password
        ttk.Label(login_frame, text="Mot de passe:", 
                 style='Normal.TLabel').grid(row=1, column=0, padx=10, pady=10, sticky='w')
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(login_frame, textvariable=self.password_var, 
                                  font=('Arial', 12), width=30, show="*")
        password_entry.grid(row=1, column=1, padx=10, pady=10)
        
        # Login button
        login_btn = ttk.Button(login_frame, text="Se Connecter", 
                              style='Primary.TButton', command=self.handle_login)
        login_btn.grid(row=2, column=0, columnspan=2, pady=30, padx=10, sticky='ew')
        
        # System info
        info_frame = tk.Frame(main_frame, bg=self.bg_color)
        info_frame.pack(side='bottom', pady=20)
        
        system_info = f"Système: {socket.gethostname()} | Utilisateur: {getpass.getuser()}"
        ttk.Label(info_frame, text=system_info, style='Normal.TLabel').pack()
        
        # Set focus to username field
        username_entry.focus_set()
        
        # Bind Enter key to login
        username_entry.bind('<Return>', lambda e: password_entry.focus())
        password_entry.bind('<Return>', lambda e: self.handle_login())
    
    def handle_login(self):
        """Handle login attempt"""
        username = self.username_var.get()
        password = self.password_var.get()
        
        if not username or not password:
            messagebox.showerror("Erreur", "Veuillez remplir tous les champs")
            return
        
        success, message = self.auth.login(username, password)
        
        if success:
            user = self.auth.get_current_user()
            messagebox.showinfo("Succès", f"Bienvenue {user['prenom']} {user['nom']}!")
            self.show_dashboard()
        else:
            messagebox.showerror("Erreur", message)
    
    def show_dashboard(self):
        """Show dashboard based on user role"""
        user = self.auth.get_current_user()
        
        if user['role'] == 'admin':
            AdminPanel(self.root, self.auth)
        elif user['role'] == 'bibliothecaire':
            LibrarianPanel(self.root, self.auth)
        elif user['role'] == 'lecteur':
            ReaderPanel(self.root, self.auth)
        else:
            messagebox.showerror("Erreur", "Rôle utilisateur invalide")
            self.show_login_screen()
    
    def logout(self):
        """Logout current user"""
        self.auth.logout()
        self.show_login_screen()

def main():
    root = tk.Tk()
    app = LibraryApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()