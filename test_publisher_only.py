#!/usr/bin/env python3
"""
Script para probar SOLO la publicación sin consumers
Esto permite ver si los mensajes llegan a TODAS las colas
"""

import sys
from datetime import datetime
from config.rabbitmq_config import RabbitMQConfig
from rabbitmq.publisher import OrderPublisher

def test_single_order_no_consumers():
    """Publicar una orden SIN consumers activos"""
    print("\n" + "="*70)
    print("🧪 TEST: PUBLICACIÓN SIN CONSUMERS")
    print("="*70)
    print("\n⚠️  Este test publica un mensaje SIN procesar")
    print("   Permite verificar que llega a TODAS las colas\n")
    
    input("Presiona Enter para continuar...")
    
    config = RabbitMQConfig()
    publisher = OrderPublisher(config)
    
    # Orden de prueba
    test_order = {
        'order_id': 'TEST-DEBUG-001',
        'user_email': 'test@debug.com',
        'books': [
            {
                'title': 'Test Book - Debug',
                'quantity': 1,
                'price': 50000
            }
        ],
        'total': 50000,
        'category': 'fiction',
        'region': 'bogota',
        'timestamp': datetime.now().isoformat()
    }
    
    print(f"\n📦 Publicando orden de prueba...")
    print(f"   Order ID: {test_order['order_id']}")
    print(f"   Category: {test_order['category']}")
    print(f"   Region: {test_order['region']}")
    
    try:
        correlation_id = publisher.publish_order(test_order)
        
        print(f"\n✅ Mensaje publicado exitosamente")
        print(f"🔗 CorrelationId: {correlation_id}")
        
        # Verificar que los mensajes llegaron a las colas
        print(f"\n" + "="*70)
        print("📊 VERIFICANDO COLAS EN RABBITMQ")
        print("="*70)
        
        connection = config.get_connection()
        channel = connection.channel()
        
        # Colas esperadas con mensajes
        expected_queues = {
            'pedido.facturacion.cola': 'Exchange Directo',
            'pedido.inventario.cola': 'Exchange Directo',
            'analitica.cola': 'Exchange Topic',
            'inventario.fisico.cola': 'Exchange Topic',
            'repartidor.region.bogota.cola': 'Exchange Topic',
            'repartidor.region.nacional.cola': 'Exchange Topic',
            'notificaciones.cola': 'Exchange Fanout',
            'registro.cola': 'Exchange Fanout',
            'monitoreo.cola': 'Exchange Fanout',
            'analitica-replicada.cola': 'Exchange Fanout'
        }
        
        print(f"\n{'Cola':<40} {'Exchange':<20} {'Mensajes'}")
        print("-"*70)
        
        all_ok = True
        for queue_name, exchange_type in expected_queues.items():
            try:
                result = channel.queue_declare(queue_name, passive=True)
                count = result.method.message_count
                
                if count > 0:
                    print(f"✅ {queue_name:<40} {exchange_type:<20} {count}")
                else:
                    print(f"❌ {queue_name:<40} {exchange_type:<20} {count} ⚠️  SIN MENSAJES")
                    all_ok = False
            except Exception as e:
                print(f"❌ {queue_name:<40} {exchange_type:<20} ERROR: {e}")
                all_ok = False
        
        connection.close()
        publisher.close()
        
        print("\n" + "="*70)
        if all_ok:
            print("✅ TODAS LAS COLAS RECIBIERON MENSAJES")
            print("="*70)
            print("\n💡 El problema NO es la publicación, sino los consumers")
            print("   que están procesando muy rápido")
        else:
            print("❌ ALGUNAS COLAS NO RECIBIERON MENSAJES")
            print("="*70)
            print("\n🔍 Posibles causas:")
            print("   1. Bindings no configurados correctamente")
            print("   2. Exchanges no declarados")
            print("   3. Routing keys incorrectas")
            print("\n💡 Verificar en RabbitMQ UI:")
            print("   http://localhost:15672 → Exchanges → Ver bindings")
        
        print("\n" + "="*70)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_single_order_no_consumers()