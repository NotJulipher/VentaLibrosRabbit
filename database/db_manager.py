"""
Gestor de base de datos para el sistema
Este módulo maneja todas las operaciones de base de datos
"""

import sqlite3
from typing import Optional, List, Tuple
from datetime import datetime

class DatabaseManager:
    """Gestor centralizado de base de datos"""
    
    def __init__(self, db_path: str = 'database/users.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializar todas las tablas necesarias"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabla de usuarios
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash BLOB NOT NULL,
                role TEXT NOT NULL DEFAULT 'customer',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla de pedidos (opcional para tracking)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                user_email TEXT NOT NULL,
                total REAL NOT NULL,
                exchange_type TEXT NOT NULL,
                category TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_email) REFERENCES users(email)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_connection(self) -> sqlite3.Connection:
        """Obtener conexión a la base de datos"""
        return sqlite3.connect(self.db_path)
    
    def save_order(self, order_data: dict, exchange_type: str, category: str = None) -> bool:
        """Guardar pedido en la base de datos"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO orders (order_id, user_email, total, exchange_type, category)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                order_data['order_id'],
                order_data['user_email'],
                order_data['total'],
                exchange_type,
                category
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error guardando pedido: {e}")
            return False
    
    def get_user_orders(self, email: str) -> List[Tuple]:
        """Obtener pedidos de un usuario"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT order_id, total, exchange_type, category, status, created_at
                FROM orders
                WHERE user_email = ?
                ORDER BY created_at DESC
            ''', (email,))
            
            orders = cursor.fetchall()
            conn.close()
            return orders
            
        except Exception as e:
            print(f"Error obteniendo pedidos: {e}")
            return []