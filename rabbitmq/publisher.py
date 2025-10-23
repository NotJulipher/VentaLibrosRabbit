import pika
import json
import uuid
from datetime import datetime
from config.rabbitmq_config import RabbitMQConfig
from utils.logger import app_logger

class OrderPublisher:
    """Publisher para gestionar publicación automática de pedidos"""
    
    def __init__(self, config: RabbitMQConfig):
        self.config = config
        self.connection = None
        self.channel = None
    
    def connect(self):
        """Establecer conexión con RabbitMQ"""
        if not self.connection or self.connection.is_closed:
            self.connection = self.config.get_connection()
            self.channel = self.connection.channel()
            print("✅ Publisher conectado a RabbitMQ")
    
    def publish_order(self, order_data: dict):
        """
        Publicar pedido a TODOS los exchanges necesarios según el flujo de negocio
        
        Flujo:
        1. Exchange Directo → Facturación e Inventario
        2. Exchange Topic → Analítica, Inventario Físico, Repartidor
        3. Exchange Fanout → Notificaciones, Registro, Monitoreo
        """
        self.connect()
        
        # Generar correlationId para trazabilidad
        correlation_id = str(uuid.uuid4())
        
        # Preparar mensaje base
        base_message = self._prepare_message(order_data, correlation_id)
        
        print(f"\n{'='*70}")
        print(f"📤 PUBLICANDO ORDEN: {order_data['order_id']}")
        print(f"🔗 CorrelationId: {correlation_id}")
        print(f"{'='*70}")
        
        # 1. Publicar a Exchange Directo (Facturación e Inventario)
        try:
            self._publish_to_directo(base_message)
        except Exception as e:
            print(f"❌ Error en exchange DIRECTO: {e}")
        
        # 2. Publicar a Exchange Topic (Analítica, Inventario Físico, Repartidor)
        try:
            self._publish_to_topic(base_message, order_data)
        except Exception as e:
            print(f"❌ Error en exchange TOPIC: {e}")
        
        # 3. Publicar a Exchange Fanout (Notificaciones broadcast)
        try:
            self._publish_to_fanout(base_message)
        except Exception as e:
            print(f"❌ Error en exchange FANOUT: {e}")
        
        print(f"{'='*70}\n")
        
        app_logger.order_created(
            order_data['order_id'],
            order_data['user_email'],
            order_data['total'],
            'AUTOMATICO'
        )
        
        return correlation_id
    
    def _prepare_message(self, order_data: dict, correlation_id: str) -> dict:
        """Preparar mensaje estándar con todos los campos requeridos"""
        return {
            'orderId': order_data['order_id'],
            'customerId': order_data['user_email'],
            'items': [
                {
                    'title': book['title'],
                    'quantity': book['quantity'],
                    'price': book['price']
                }
                for book in order_data['books']
            ],
            'total': order_data['total'],
            'timestamp': datetime.now().isoformat(),
            'correlationId': correlation_id,
            'metadata': {
                'source': 'backend',
                'version': '1.0',
                'category': order_data.get('category', 'general'),
                'region': order_data.get('region', 'bogota')
            }
        }
    
    def _publish_to_directo(self, message: dict):
        """
        Publicar a Exchange Directo
        - pedido.facturacion → pedido.facturacion.cola
        - pedido.inventario → pedido.inventario.cola
        """
        exchange = self.config.EXCHANGES['directo']['name']
        
        print(f"\n1️⃣  EXCHANGE DIRECTO: {exchange}")
        print(f"   {'─'*60}")
        
        # Publicar a facturación
        routing_key_fact = self.config.ROUTING_KEYS['facturacion']
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key_fact,
                body=json.dumps({**message, 'service': 'facturacion'}, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId'],
                    headers={'retry-count': 0}
                )
            )
            print(f"   ✅ → {routing_key_fact} → pedido.facturacion.cola")
            app_logger.message_sent(exchange, routing_key_fact, 'pedido.facturacion.cola')
        except Exception as e:
            print(f"   ❌ Error en facturación: {e}")
            raise
        
        # Publicar a inventario
        routing_key_inv = self.config.ROUTING_KEYS['inventario']
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key_inv,
                body=json.dumps({**message, 'service': 'inventario'}, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId'],
                    headers={'retry-count': 0}
                )
            )
            print(f"   ✅ → {routing_key_inv} → pedido.inventario.cola")
            app_logger.message_sent(exchange, routing_key_inv, 'pedido.inventario.cola')
        except Exception as e:
            print(f"   ❌ Error en inventario: {e}")
            raise
    
    def _publish_to_topic(self, message: dict, order_data: dict):
        """
        Publicar a Exchange Topic con routing keys específicas
        - analitica.compra.{categoria}
        - inventario.fisico.actualizacion
        - repartidor.region.{region}
        """
        exchange = self.config.EXCHANGES['topic']['name']
        category = order_data.get('category', 'general')
        region = message['metadata'].get('region', 'bogota')
        
        print(f"\n2️⃣  EXCHANGE TOPIC: {exchange}")
        print(f"   {'─'*60}")
        
        # Analítica con categoría
        routing_key_analitica = f"analitica.compra.{category}"
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key_analitica,
                body=json.dumps({**message, 'service': 'analitica'}, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId']
                )
            )
            print(f"   ✅ → {routing_key_analitica} → analitica.cola")
            app_logger.message_sent(exchange, routing_key_analitica, 'analitica.cola')
        except Exception as e:
            print(f"   ❌ Error en analítica: {e}")
            raise
        
        # Inventario físico
        routing_key_inventario = self.config.ROUTING_KEYS['inventario_fisico']
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key_inventario,
                body=json.dumps({**message, 'service': 'inventario_fisico'}, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId']
                )
            )
            print(f"   ✅ → {routing_key_inventario} → inventario.fisico.cola")
            app_logger.message_sent(exchange, routing_key_inventario, 'inventario.fisico.cola')
        except Exception as e:
            print(f"   ❌ Error en inventario físico: {e}")
            raise
        
        # Repartidor según región
        routing_key_repartidor = f"repartidor.region.{region}"
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key_repartidor,
                body=json.dumps({**message, 'service': 'repartidor'}, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId']
                )
            )
            print(f"   ✅ → {routing_key_repartidor} → repartidor.region.*.cola")
            app_logger.message_sent(exchange, routing_key_repartidor, f'repartidor.region.{region}.cola')
        except Exception as e:
            print(f"   ❌ Error en repartidor: {e}")
            raise
    
    def _publish_to_fanout(self, message: dict):
        """
        Publicar a Exchange Fanout (broadcast)
        Llega a: notificaciones, registro, monitoreo, analitica-replicada
        """
        exchange = self.config.EXCHANGES['fanout']['name']
        
        print(f"\n3️⃣  EXCHANGE FANOUT: {exchange}")
        print(f"   {'─'*60}")
        
        notification_message = {
            **message,
            'service': 'broadcast',
            'notificationType': 'new_order'
        }
        
        try:
            self.channel.basic_publish(
                exchange=exchange,
                routing_key='',  # Fanout ignora routing key
                body=json.dumps(notification_message, ensure_ascii=False),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json',
                    correlation_id=message['correlationId']
                )
            )
            print(f"   ✅ → (broadcast) → TODAS las colas fanout")
            print(f"      • notificaciones.cola")
            print(f"      • registro.cola")
            print(f"      • monitoreo.cola")
            print(f"      • analitica-replicada.cola")
            app_logger.message_sent(exchange, 'broadcast', 'notificaciones, registro, monitoreo, analitica-replicada')
        except Exception as e:
            print(f"   ❌ Error en fanout: {e}")
            raise
    
    def close(self):
        """Cerrar conexión"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            print("🔌 Conexión de publisher cerrada")