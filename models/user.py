import bcrypt
import sqlite3
from typing import Optional, Tuple

class User:
    """Modelo de usuario con autenticación"""
    
    def __init__(self, email: str, password: str = None, user_id: int = None, role: str = 'customer'):
        self.user_id = user_id
        self.email = email
        self.password_hash = None
        self.role = role  # customer, provider, admin
        
        if password:
            self.set_password(password)
    
    def set_password(self, password: str):
        """Hash de contraseña con bcrypt"""
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    def check_password(self, password: str) -> bool:
        """Verificar contraseña"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash)


class UserManager:
    """Gestor de usuarios con SQLite"""
    
    def __init__(self, db_path: str = 'database/users.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializar base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash BLOB NOT NULL,
                role TEXT NOT NULL DEFAULT 'customer',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def register_user(self, email: str, password: str, role: str = 'customer') -> Tuple[bool, str]:
        """Registrar nuevo usuario"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Verificar si el email ya existe
            cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
            if cursor.fetchone():
                return False, "El correo ya está registrado"
            
            # Crear usuario
            user = User(email, password, role=role)
            
            cursor.execute(
                'INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)',
                (email, user.password_hash, role)
            )
            
            conn.commit()
            conn.close()
            
            return True, "Usuario registrado exitosamente"
            
        except Exception as e:
            return False, f"Error al registrar: {str(e)}"
    
    def authenticate_user(self, email: str, password: str) -> Tuple[bool, Optional[User]]:
        """Autenticar usuario"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT id, email, password_hash, role FROM users WHERE email = ?',
                (email,)
            )
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return False, None
            
            user_id, email, password_hash, role = row
            user = User(email, user_id=user_id, role=role)
            user.password_hash = password_hash
            
            if user.check_password(password):
                return True, user
            else:
                return False, None
                
        except Exception as e:
            print(f"Error en autenticación: {e}")
            return False, None
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Obtener usuario por email"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT id, email, role FROM users WHERE email = ?',
                (email,)
            )
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                user_id, email, role = row
                return User(email, user_id=user_id, role=role)
            
            return None
            
        except Exception as e:
            print(f"Error al obtener usuario: {e}")
            return None