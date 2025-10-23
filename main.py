import sys
import os
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from config.rabbitmq_config import RabbitMQConfig
from rabbitmq.publisher import OrderPublisher
from rabbitmq.consumer import ServiceConsumers
from gui.login_window import LoginWindow
from gui.catalog_window import CatalogWindow
from utils.logger import app_logger

class ApplicationController(QObject):
    """Controlador principal de la aplicación"""
    
    def __init__(self):
        super().__init__()
        self.config = RabbitMQConfig()
        self.publisher = None
        self.consumers = None
        self.current_user = None
        
        # Ventanas
        self.login_window = None
        self.catalog_window = None
    
    def start(self):
        """Iniciar aplicación"""
        try:
            print("\n" + "="*70)
            print("🚀 INICIANDO SISTEMA DE VENTAS DE LIBROS")
            print("="*70)
            
            # Configurar RabbitMQ
            print("\n🔧 Configurando RabbitMQ...")
            self.config.setup_exchanges_and_queues()
            print("✅ RabbitMQ configurado correctamente")
            
            # Inicializar publisher
            print("\n📤 Inicializando Publisher...")
            self.publisher = OrderPublisher(self.config)
            print("✅ Publisher listo")
            
            # Inicializar y arrancar consumers
            print("\n📥 Inicializando Consumers...")
            self.consumers = ServiceConsumers(self.config)
            self.consumers.start_all()
            
            print("\n" + "="*70)
            print("✅ SISTEMA COMPLETAMENTE INICIALIZADO")
            print("="*70)
            print("\n📊 Monitoreo disponible en:")
            print("   🌐 http://localhost:15672")
            print("   👤 Usuario: guest | Contraseña: guest")
            print("\n💡 Navegue a 'Queues' para ver mensajes en tiempo real")
            print("="*70 + "\n")
            
            # Mostrar login
            self.show_login()
            
        except Exception as e:
            error_msg = (
                f'No se pudo conectar a RabbitMQ:\n{str(e)}\n\n'
                f'Asegúrese de que:\n'
                f'1. RabbitMQ esté corriendo (sudo service rabbitmq-server start)\n'
                f'2. El puerto 5672 esté disponible\n'
                f'3. El virtual host "libros" exista\n'
                f'4. Las credenciales sean correctas\n\n'
                f'Comandos útiles:\n'
                f'  sudo rabbitmq-plugins enable rabbitmq_management\n'
                f'  sudo rabbitmqctl add_vhost libros\n'
                f'  sudo rabbitmqctl set_permissions -p libros guest ".*" ".*" ".*"'
            )
            QMessageBox.critical(None, 'Error de Conexión', error_msg)
            app_logger.critical(f"Error al iniciar: {e}")
            sys.exit(1)
    
    def show_login(self):
        """Mostrar ventana de login"""
        self.login_window = LoginWindow()
        self.login_window.login_successful.connect(self.on_login_success)
        self.login_window.show()
    
    @pyqtSlot(object)
    def on_login_success(self, user):
        """Manejar login exitoso"""
        self.current_user = user
        app_logger.info(f"Usuario autenticado: {user.email}")
        print(f"\n✅ Usuario autenticado: {user.email}\n")
        
        # Mostrar catálogo
        self.catalog_window = CatalogWindow(user)
        self.catalog_window.order_created.connect(self.handle_order)
        self.catalog_window.show()
    
    @pyqtSlot(dict)
    def handle_order(self, order_data: dict):
        """
        Manejar creación de pedido
        El publisher automáticamente enruta a todos los exchanges necesarios
        """
        try:
            print("\n" + "="*70)
            print(f"📦 PROCESANDO NUEVO PEDIDO")
            print("="*70)
            print(f"🆔 Pedido: #{order_data['order_id']}")
            print(f"👤 Cliente: {order_data['user_email']}")
            print(f"📚 Categoría: {order_data['category']}")
            print(f"📍 Región: {order_data['region']}")
            print(f"💰 Total: ${order_data['total']:,} COP")
            print(f"📦 Items: {len(order_data['books'])} productos")
            print("="*70)
            
            # Publicar a TODOS los exchanges automáticamente
            correlation_id = self.publisher.publish_order(order_data)
            
            print(f"\n✅ Pedido publicado exitosamente")
            print(f"🔗 Correlation ID: {correlation_id}")
            print(f"\n📋 Flujo de procesamiento:")
            print(f"   1️⃣  Exchange DIRECTO → Facturación e Inventario")
            print(f"   2️⃣  Exchange TOPIC → Analítica, Inventario Físico, Repartidor")
            print(f"   3️⃣  Exchange FANOUT → Notificaciones, Registro, Monitoreo")
            print("\n💡 Los consumers están procesando el pedido...")
            print("="*70 + "\n")
            
            app_logger.info(
                f"Pedido {order_data['order_id']} procesado con correlationId {correlation_id}"
            )
            
        except Exception as e:
            error_msg = f'Error al procesar pedido:\n{str(e)}'
            print(f"\n❌ {error_msg}\n")
            app_logger.error(f"Error procesando pedido: {e}")
            
            QMessageBox.critical(
                self.catalog_window,
                'Error',
                error_msg
            )
    
    def cleanup(self):
        """Limpiar recursos al cerrar"""
        print("\n" + "="*70)
        print("🧹 CERRANDO APLICACIÓN")
        print("="*70)
        
        if self.consumers:
            self.consumers.stop_all()
            self.consumers.close_all()
            print("✅ Consumers detenidos y cerrados")
        
        if self.publisher:
            self.publisher.close()
            print("✅ Publisher cerrado")
        
        app_logger.info("Aplicación cerrada correctamente")
        print("\n👋 ¡Hasta pronto!")
        print("="*70 + "\n")


def main():
    """Función principal"""
    # Crear directorio de base de datos si no existe
    os.makedirs('database', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # Crear aplicación Qt
    app = QApplication(sys.argv)
    app.setApplicationName('Sistema de Ventas de Libros')
    
    # Crear controlador
    controller = ApplicationController()
    
    # Manejar cierre de aplicación
    app.aboutToQuit.connect(controller.cleanup)
    
    # Iniciar aplicación
    controller.start()
    
    # Ejecutar loop de eventos
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()