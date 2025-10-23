import pika
import json
import threading
import time
from typing import Callable, Set
from config.rabbitmq_config import RabbitMQConfig
from utils.logger import app_logger

class IdempotentConsumer:
    """Consumer base con control de idempotencia"""
    
    def __init__(self, config: RabbitMQConfig, queue_name: str, service_name: str, 
                 callback: Callable, max_retries: int = 3):
        self.config = config
        self.queue_name = queue_name
        self.service_name = service_name
        self.callback = callback
        self.max_retries = max_retries
        self.connection = None
        self.channel = None
        self.consumer_tag = None
        self.is_consuming = False
        self.processed_messages: Set[str] = set()  # Control de idempotencia
        self._lock = threading.Lock()
    
    def connect(self):
        """Establecer conexión con RabbitMQ"""
        self.connection = self.config.get_connection()
        self.channel = self.connection.channel()
        self.channel.basic_qos(prefetch_count=1)
    
    def is_processed(self, correlation_id: str) -> bool:
        """Verificar si el mensaje ya fue procesado (idempotencia)"""
        with self._lock:
            if correlation_id in self.processed_messages:
                return True
            self.processed_messages.add(correlation_id)
            # Mantener solo últimos 1000 IDs para evitar memory leak
            if len(self.processed_messages) > 1000:
                self.processed_messages.pop()
            return False
    
    def start_consuming(self):
        """Iniciar consumo de mensajes en un thread separado"""
        if self.is_consuming:
            return
        
        def consume():
            try:
                self.connect()
                
                def on_message(ch, method, properties, body):
                    retry_count = 0
                    if properties.headers:
                        retry_count = properties.headers.get('retry-count', 0)
                    
                    try:
                        message = json.loads(body)
                        correlation_id = message.get('correlationId', 'unknown')
                        order_id = message.get('orderId', 'N/A')
                        
                        # Control de idempotencia
                        if self.is_processed(correlation_id):
                            app_logger.info(
                                f"[{self.service_name}] Mensaje duplicado ignorado: {order_id} "
                                f"(correlationId: {correlation_id})"
                            )
                            ch.basic_ack(delivery_tag=method.delivery_tag)
                            return
                        
                        app_logger.info(
                            f"[{self.service_name}] 📥 Procesando pedido {order_id} "
                            f"(correlationId: {correlation_id}, retry: {retry_count})"
                        )
                        
                        # Procesar mensaje
                        success = self.callback(message, method.routing_key)
                        
                        if success:
                            ch.basic_ack(delivery_tag=method.delivery_tag)
                            app_logger.info(
                                f"[{self.service_name}] ✅ Pedido {order_id} procesado exitosamente"
                            )
                        else:
                            # Retry logic
                            if retry_count < self.max_retries:
                                app_logger.warning(
                                    f"[{self.service_name}] ⚠️ Reintentando pedido {order_id} "
                                    f"(intento {retry_count + 1}/{self.max_retries})"
                                )
                                
                                # Reencolar con retry count incrementado
                                new_headers = {'retry-count': retry_count + 1}
                                ch.basic_publish(
                                    exchange='',
                                    routing_key=self.queue_name,
                                    body=body,
                                    properties=pika.BasicProperties(
                                        delivery_mode=2,
                                        headers=new_headers,
                                        correlation_id=correlation_id
                                    )
                                )
                                ch.basic_ack(delivery_tag=method.delivery_tag)
                            else:
                                # Max retries alcanzado - enviar a DLQ
                                app_logger.error(
                                    f"[{self.service_name}] ❌ Max retries alcanzado para {order_id}, "
                                    f"enviando a DLQ"
                                )
                                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                        
                    except json.JSONDecodeError as e:
                        app_logger.error(f"[{self.service_name}] Error JSON: {e}")
                        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                    except Exception as e:
                        app_logger.error(f"[{self.service_name}] Error procesando: {e}")
                        if retry_count < self.max_retries:
                            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                        else:
                            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                
                self.consumer_tag = self.channel.basic_consume(
                    queue=self.queue_name,
                    on_message_callback=on_message,
                    auto_ack=False
                )
                
                self.is_consuming = True
                print(f"🎧 [{self.service_name}] Escuchando cola '{self.queue_name}'...")
                self.channel.start_consuming()
                
            except Exception as e:
                app_logger.error(f"[{self.service_name}] Error en consumer: {e}")
                self.is_consuming = False
        
        consumer_thread = threading.Thread(target=consume, daemon=True)
        consumer_thread.start()
    
    def stop_consuming(self):
        """Detener consumo de mensajes"""
        if self.channel and self.consumer_tag:
            self.channel.basic_cancel(self.consumer_tag)
            self.is_consuming = False
            print(f"🛑 [{self.service_name}] Consumer detenido")
    
    def close(self):
        """Cerrar conexión"""
        self.stop_consuming()
        if self.connection and not self.connection.is_closed:
            self.connection.close()


class ServiceConsumers:
    """Gestor de todos los consumers de servicios"""
    
    def __init__(self, config: RabbitMQConfig):
        self.config = config
        self.consumers = []
        self._setup_consumers()
    
    def _setup_consumers(self):
        """Configurar todos los consumers necesarios"""
        
        # Consumer para Facturación (crítico - con retry)
        facturacion_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['facturacion']['name'],
            'FACTURACION',
            self._process_facturacion,
            max_retries=3
        )
        self.consumers.append(facturacion_consumer)
        
        # Consumer para Inventario Directo (crítico - con retry)
        inventario_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['inventario_directo']['name'],
            'INVENTARIO',
            self._process_inventario,
            max_retries=3
        )
        self.consumers.append(inventario_consumer)
        
        # Consumer para Analítica
        analitica_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['analitica']['name'],
            'ANALITICA',
            self._process_analitica,
            max_retries=1
        )
        self.consumers.append(analitica_consumer)
        
        # Consumer para Inventario Físico
        inventario_fisico_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['inventario_fisico']['name'],
            'INVENTARIO_FISICO',
            self._process_inventario_fisico,
            max_retries=2
        )
        self.consumers.append(inventario_fisico_consumer)
        
        # Consumer para Repartidor Bogotá
        repartidor_bog_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['repartidor_bogota']['name'],
            'REPARTIDOR_BOGOTA',
            self._process_repartidor,
            max_retries=2
        )
        self.consumers.append(repartidor_bog_consumer)
        
        # Consumer para Repartidor Nacional
        repartidor_nal_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['repartidor_nacional']['name'],
            'REPARTIDOR_NACIONAL',
            self._process_repartidor,
            max_retries=2
        )
        self.consumers.append(repartidor_nal_consumer)
        
        # Consumers para Fanout (notificaciones)
        notif_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['notificaciones']['name'],
            'NOTIFICACIONES',
            self._process_notificaciones,
            max_retries=1
        )
        self.consumers.append(notif_consumer)
        
        registro_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['registro']['name'],
            'REGISTRO',
            self._process_registro,
            max_retries=1
        )
        self.consumers.append(registro_consumer)
        
        monitoreo_consumer = IdempotentConsumer(
            self.config,
            self.config.QUEUES['monitoreo']['name'],
            'MONITOREO',
            self._process_monitoreo,
            max_retries=1
        )
        self.consumers.append(monitoreo_consumer)
    
    # Procesadores de cada servicio
    
    def _process_facturacion(self, message: dict, routing_key: str) -> bool:
        """Procesar pedido en facturación"""
        try:
            order_id = message['orderId']
            total = message['total']
            customer = message['customerId']
            
            print(f"\n💰 [FACTURACION] Generando factura para pedido {order_id}")
            print(f"   Cliente: {customer}")
            print(f"   Total: ${total:,} COP")
            print(f"   Items: {len(message['items'])} productos")
            
            # Simular procesamiento
            time.sleep(0.5)
            
            print(f"   ✅ Factura generada exitosamente\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en facturación: {e}")
            return False
    
    def _process_inventario(self, message: dict, routing_key: str) -> bool:
        """Procesar actualización de inventario"""
        try:
            order_id = message['orderId']
            items = message['items']
            
            print(f"\n📦 [INVENTARIO] Actualizando stock para pedido {order_id}")
            for item in items:
                print(f"   - {item['title']}: -{item['quantity']} unidades")
            
            time.sleep(0.3)
            print(f"   ✅ Inventario actualizado\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en inventario: {e}")
            return False
    
    def _process_analitica(self, message: dict, routing_key: str) -> bool:
        """Procesar datos analíticos"""
        try:
            order_id = message['orderId']
            category = message['metadata'].get('category', 'N/A')
            
            print(f"\n📊 [ANALITICA] Registrando datos de pedido {order_id}")
            print(f"   Categoría: {category}")
            print(f"   Routing Key: {routing_key}")
            print(f"   ✅ Datos analíticos guardados\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en analítica: {e}")
            return False
    
    def _process_inventario_fisico(self, message: dict, routing_key: str) -> bool:
        """Procesar inventario físico/almacén"""
        try:
            order_id = message['orderId']
            items = message['items']
            
            print(f"\n🏭 [INVENTARIO_FISICO] Preparando orden {order_id} en almacén")
            print(f"   Items a preparar: {len(items)}")
            time.sleep(0.4)
            print(f"   ✅ Orden lista para despacho\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en inventario físico: {e}")
            return False
    
    def _process_repartidor(self, message: dict, routing_key: str) -> bool:
        """Procesar asignación de repartidor"""
        try:
            order_id = message['orderId']
            region = message['metadata'].get('region', 'N/A')
            customer = message['customerId']
            
            print(f"\n🚚 [REPARTIDOR] Asignando entrega para pedido {order_id}")
            print(f"   Región: {region}")
            print(f"   Cliente: {customer}")
            print(f"   Routing Key: {routing_key}")
            
            time.sleep(0.3)
            
            # Simular coordinación
            import random
            dias = random.randint(2, 5)
            print(f"   ✅ Entrega programada en {dias} días hábiles\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en repartidor: {e}")
            return False
    
    def _process_notificaciones(self, message: dict, routing_key: str) -> bool:
        """Procesar envío de notificaciones"""
        try:
            order_id = message['orderId']
            customer = message['customerId']
            
            print(f"\n📧 [NOTIFICACIONES] Enviando email a {customer}")
            print(f"   Pedido: {order_id}")
            print(f"   ✅ Email enviado\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en notificaciones: {e}")
            return False
    
    def _process_registro(self, message: dict, routing_key: str) -> bool:
        """Procesar registro de auditoría"""
        try:
            order_id = message['orderId']
            timestamp = message['timestamp']
            
            print(f"\n📝 [REGISTRO] Guardando auditoría de pedido {order_id}")
            print(f"   Timestamp: {timestamp}")
            print(f"   ✅ Registro guardado\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en registro: {e}")
            return False
    
    def _process_monitoreo(self, message: dict, routing_key: str) -> bool:
        """Procesar métricas de monitoreo"""
        try:
            order_id = message['orderId']
            total = message['total']
            
            print(f"\n📈 [MONITOREO] Actualizando métricas")
            print(f"   Pedido: {order_id}")
            print(f"   Valor: ${total:,} COP")
            print(f"   ✅ Métricas actualizadas\n")
            return True
        except Exception as e:
            app_logger.error(f"Error en monitoreo: {e}")
            return False
    
    def start_all(self):
        """Iniciar todos los consumers"""
        print("\n" + "="*60)
        print("🚀 INICIANDO TODOS LOS CONSUMERS")
        print("="*60)
        for consumer in self.consumers:
            consumer.start_consuming()
            time.sleep(0.2)
        print("="*60 + "\n")
    
    def stop_all(self):
        """Detener todos los consumers"""
        print("\n🛑 Deteniendo todos los consumers...")
        for consumer in self.consumers:
            consumer.stop_consuming()
        print("✅ Todos los consumers detenidos\n")
    
    def close_all(self):
        """Cerrar todas las conexiones"""
        for consumer in self.consumers:
            consumer.close()
        self.consumers.clear()
        print("✅ Todas las conexiones cerradas\n")