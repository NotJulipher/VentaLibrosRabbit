import pika
import json
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

class RabbitMQConfig:
    """Configuración centralizada de RabbitMQ con nombres en español"""
    
    def __init__(self):
        self.host = os.getenv('RABBITMQ_HOST', 'localhost')
        self.port = int(os.getenv('RABBITMQ_PORT', 5672))
        self.virtual_host = os.getenv('RABBITMQ_VHOST', 'libros')
        self.username = os.getenv('RABBITMQ_USER', 'guest')
        self.password = os.getenv('RABBITMQ_PASS', 'guest')
        
        # Exchanges en español
        self.EXCHANGES = {
            'directo': {
                'name': 'pedido.directo',
                'type': 'direct',
                'durable': True
            },
            'topic': {
                'name': 'compra.segmentada',
                'type': 'topic',
                'durable': True
            },
            'fanout': {
                'name': 'compra.difusion',
                'type': 'fanout',
                'durable': True
            }
        }
        
        # Colas con configuración de DLQ
        self.QUEUES = {
            # Colas para exchange directo
            'facturacion': {
                'name': 'pedido.facturacion.cola',
                'durable': True,
                'arguments': {
                    'x-dead-letter-exchange': 'dlx.pedido',
                    'x-dead-letter-routing-key': 'dlq.facturacion'
                }
            },
            'inventario_directo': {
                'name': 'pedido.inventario.cola',
                'durable': True,
                'arguments': {
                    'x-dead-letter-exchange': 'dlx.pedido',
                    'x-dead-letter-routing-key': 'dlq.inventario'
                }
            },
            # Colas para exchange topic
            'analitica': {
                'name': 'analitica.cola',
                'durable': True,
                'arguments': {}
            },
            'inventario_fisico': {
                'name': 'inventario.fisico.cola',
                'durable': True,
                'arguments': {}
            },
            'repartidor_bogota': {
                'name': 'repartidor.region.bogota.cola',
                'durable': True,
                'arguments': {}
            },
            'repartidor_nacional': {
                'name': 'repartidor.region.nacional.cola',
                'durable': True,
                'arguments': {}
            },
            # Colas para exchange fanout
            'notificaciones': {
                'name': 'notificaciones.cola',
                'durable': True,
                'arguments': {}
            },
            'registro': {
                'name': 'registro.cola',
                'durable': True,
                'arguments': {}
            },
            'monitoreo': {
                'name': 'monitoreo.cola',
                'durable': True,
                'arguments': {}
            },
            'analitica_replicada': {
                'name': 'analitica-replicada.cola',
                'durable': True,
                'arguments': {}
            },
            # Dead Letter Queues
            'dlq_facturacion': {
                'name': 'dlq.facturacion.cola',
                'durable': True,
                'arguments': {}
            },
            'dlq_inventario': {
                'name': 'dlq.inventario.cola',
                'durable': True,
                'arguments': {}
            }
        }
        
        # Routing keys en español
        self.ROUTING_KEYS = {
            # Directo
            'facturacion': 'pedido.facturacion',
            'inventario': 'pedido.inventario',
            # Topic
            'analitica_general': 'analitica.compra.general',
            'analitica_categoria': 'analitica.compra.{categoria}',
            'inventario_fisico': 'inventario.fisico.actualizacion',
            'repartidor_bogota': 'repartidor.region.bogota',
            'repartidor_nacional': 'repartidor.region.nacional'
        }
    
    def get_connection(self) -> pika.BlockingConnection:
        """Crear conexión a RabbitMQ"""
        credentials = pika.PlainCredentials(self.username, self.password)
        parameters = pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            virtual_host=self.virtual_host,
            credentials=credentials,
            heartbeat=600,
            blocked_connection_timeout=300
        )
        return pika.BlockingConnection(parameters)
    
    def setup_exchanges_and_queues(self):
        """Crear exchanges, queues y bindings con políticas de retry"""
        connection = self.get_connection()
        channel = connection.channel()
        
        try:
            # Declarar Dead Letter Exchange
            channel.exchange_declare(
                exchange='dlx.pedido',
                exchange_type='direct',
                durable=True
            )
            print("✓ Dead Letter Exchange 'dlx.pedido' creado")
            
            # Declarar exchanges principales
            for exchange_info in self.EXCHANGES.values():
                channel.exchange_declare(
                    exchange=exchange_info['name'],
                    exchange_type=exchange_info['type'],
                    durable=exchange_info['durable']
                )
                print(f"✓ Exchange '{exchange_info['name']}' ({exchange_info['type']}) creado")
            
            # Declarar colas
            for queue_info in self.QUEUES.values():
                channel.queue_declare(
                    queue=queue_info['name'],
                    durable=queue_info['durable'],
                    arguments=queue_info['arguments']
                )
                print(f"✓ Queue '{queue_info['name']}' creada")
            
            # Bindings para DIRECTO exchange
            channel.queue_bind(
                exchange=self.EXCHANGES['directo']['name'],
                queue=self.QUEUES['facturacion']['name'],
                routing_key=self.ROUTING_KEYS['facturacion']
            )
            channel.queue_bind(
                exchange=self.EXCHANGES['directo']['name'],
                queue=self.QUEUES['inventario_directo']['name'],
                routing_key=self.ROUTING_KEYS['inventario']
            )
            print("✓ Bindings para exchange directo configurados")
            
            # Bindings para TOPIC exchange
            channel.queue_bind(
                exchange=self.EXCHANGES['topic']['name'],
                queue=self.QUEUES['analitica']['name'],
                routing_key='analitica.#'
            )
            channel.queue_bind(
                exchange=self.EXCHANGES['topic']['name'],
                queue=self.QUEUES['inventario_fisico']['name'],
                routing_key='inventario.fisico.#'
            )
            channel.queue_bind(
                exchange=self.EXCHANGES['topic']['name'],
                queue=self.QUEUES['repartidor_bogota']['name'],
                routing_key='repartidor.region.bogota'
            )
            channel.queue_bind(
                exchange=self.EXCHANGES['topic']['name'],
                queue=self.QUEUES['repartidor_nacional']['name'],
                routing_key='repartidor.region.#'
            )
            print("✓ Bindings para exchange topic configurados")
            
            # Bindings para FANOUT exchange
            for queue_key in ['notificaciones', 'registro', 'monitoreo', 'analitica_replicada']:
                channel.queue_bind(
                    exchange=self.EXCHANGES['fanout']['name'],
                    queue=self.QUEUES[queue_key]['name']
                )
            print("✓ Bindings para exchange fanout configurados")
            
            # Bindings para DLQ
            channel.queue_bind(
                exchange='dlx.pedido',
                queue=self.QUEUES['dlq_facturacion']['name'],
                routing_key='dlq.facturacion'
            )
            channel.queue_bind(
                exchange='dlx.pedido',
                queue=self.QUEUES['dlq_inventario']['name'],
                routing_key='dlq.inventario'
            )
            print("✓ Bindings para Dead Letter Queues configurados")
            
            print("\n✅ Configuración completa de RabbitMQ finalizada")
            
        finally:
            connection.close()