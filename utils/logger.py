"""
Sistema de logging para la aplicación
"""

import logging
from datetime import datetime
import os

class CustomLogger:
    """Logger personalizado para el sistema"""
    
    def __init__(self, name: str = 'BookStore', log_file: str = 'logs/app.log'):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Crear directorio de logs si no existe
        os.makedirs('logs', exist_ok=True)
        
        # Formato
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler para archivo
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        
        # Handler para consola
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Agregar handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def debug(self, message: str):
        """Log nivel debug"""
        self.logger.debug(message)
    
    def info(self, message: str):
        """Log nivel info"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log nivel warning"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log nivel error"""
        self.logger.error(message)
    
    def critical(self, message: str):
        """Log nivel critical"""
        self.logger.critical(message)
    
    def order_created(self, order_id: str, user: str, total: float, exchange: str):
        """Log específico para creación de pedido"""
        self.info(
            f"PEDIDO CREADO - ID: {order_id} | Usuario: {user} | "
            f"Total: ${total:,.0f} | Exchange: {exchange.upper()}"
        )
    
    def message_sent(self, exchange: str, routing_key: str, queue: str = None):
        """Log específico para mensajes enviados"""
        queue_info = f" → {queue}" if queue else ""
        self.info(
            f"MENSAJE ENVIADO - Exchange: {exchange} | "
            f"Routing Key: {routing_key}{queue_info}"
        )


# Logger global
app_logger = CustomLogger()