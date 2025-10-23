# 📚 Sistema de Ventas de Libros con RabbitMQ

Sistema de gestión de pedidos de libros con arquitectura orientada a eventos usando RabbitMQ. El sistema implementa automáticamente el enrutamiento de mensajes a través de múltiples exchanges sin intervención del usuario.

## 🎯 Características Principales

- **Enrutamiento Automático**: El backend decide internamente qué exchanges y routing keys usar
- **Idempotencia**: Los consumers detectan y manejan mensajes duplicados
- **Reintentos Automáticos**: Sistema de retry con Dead Letter Queues (DLQ) para servicios críticos
- **Trazabilidad Completa**: Cada orden tiene un correlationId único para seguimiento end-to-end
- **Múltiples Servicios**: Facturación, Inventario, Logística, Analítica, Notificaciones

## 🏗️ Arquitectura

### Flujo de Negocio

```
Cliente realiza compra
    ↓
Backend publica a 3 exchanges simultáneamente:
    ↓
1. Exchange DIRECTO (pedido.directo)
   ├─→ pedido.facturacion.cola (Facturación)
   └─→ pedido.inventario.cola (Inventario)
    
2. Exchange TOPIC (compra.segmentada)
   ├─→ analitica.cola (pattern: analitica.#)
   ├─→ inventario.fisico.cola (pattern: inventario.fisico.#)
   └─→ repartidor.region.{region}.cola (pattern: repartidor.region.#)
    
3. Exchange FANOUT (compra.difusion)
   ├─→ notificaciones.cola (Broadcast)
   ├─→ registro.cola (Broadcast)
   ├─→ monitoreo.cola (Broadcast)
   └─→ analitica-replicada.cola (Broadcast)
```

### Exchanges y Colas

#### 1️⃣ Exchange Directo: `pedido.directo`

| Cola | Routing Key | Servicio | Retry |
|------|-------------|----------|-------|
| `pedido.facturacion.cola` | `pedido.facturacion` | Facturación | 3 intentos |
| `pedido.inventario.cola` | `pedido.inventario` | Inventario | 3 intentos |

#### 2️⃣ Exchange Topic: `compra.segmentada`

| Cola | Binding Pattern | Servicio | Retry |
|------|----------------|----------|-------|
| `analitica.cola` | `analitica.#` | Analítica | 1 intento |
| `inventario.fisico.cola` | `inventario.fisico.#` | Almacén | 2 intentos |
| `repartidor.region.bogota.cola` | `repartidor.region.bogota` | Courier Bogotá | 2 intentos |
| `repartidor.region.nacional.cola` | `repartidor.region.#` | Courier Nacional | 2 intentos |

#### 3️⃣ Exchange Fanout: `compra.difusion`

| Cola | Servicio | Retry |
|------|----------|-------|
| `notificaciones.cola` | Email/SMS | 1 intento |
| `registro.cola` | Auditoría | 1 intento |
| `monitoreo.cola` | Métricas | 1 intento |
| `analitica-replicada.cola` | Analítica Backup | 1 intento |

### Dead Letter Queues (DLQ)

Servicios críticos tienen DLQ configuradas:
- `dlq.facturacion.cola` - Mensajes fallidos de facturación
- `dlq.inventario.cola` - Mensajes fallidos de inventario

## 📋 Requisitos Previos

### Software Necesario

1. **Python 3.8+**
2. **RabbitMQ 3.8+**
3. **SQLite3** (incluido en Python)

### Instalar RabbitMQ

#### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install rabbitmq-server
sudo systemctl enable rabbitmq-server
sudo systemctl start rabbitmq-server
```

#### macOS
```bash
brew update
brew install rabbitmq
brew services start rabbitmq
```

#### Windows
Descargar instalador desde: https://www.rabbitmq.com/download.html

### Habilitar Management UI

```bash
sudo rabbitmq-plugins enable rabbitmq_management
```

Acceder en: http://localhost:15672 (usuario: guest, contraseña: guest)

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone <repository-url>
cd sistema-ventas-libros
```

### 2. Crear entorno virtual

```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar RabbitMQ

Crear virtual host y permisos:

```bash
sudo rabbitmqctl add_vhost libros
sudo rabbitmqctl set_permissions -p libros guest ".*" ".*" ".*"
```

### 5. Configurar variables de entorno

```bash
cp .env.example .env
# Editar .env con sus configuraciones
```

### 6. Ejecutar la aplicación

```bash
python main.py
```

## 📖 Uso del Sistema

### 1. Registro e Inicio de Sesión

1. Ejecutar `python main.py`
2. Registrarse con email y contraseña (mínimo 6 caracteres)
3. Iniciar sesión con las credenciales

### 2. Realizar una Compra

1. Seleccionar categoría de libros (fiction, science, technology)
2. Elegir libros y cantidad
3. Agregar al carrito
4. Click en "Realizar Pedido"
5. El sistema automáticamente:
   - Genera factura
   - Actualiza inventario
   - Asigna repartidor
   - Envía notificaciones
   - Registra analítica

### 3. Monitorear en RabbitMQ UI

1. Abrir http://localhost:15672
2. Login: guest / guest
3. Ir a pestaña **Queues**
4. Seleccionar virtual host **libros**
5. Click en cualquier cola
6. Click en **Get Messages** para ver mensajes procesados

## 🧪 Casos de Prueba

### Caso 1: Compra Simple

**Objetivo**: Verificar que un pedido se enruta correctamente a todos los servicios

**Pasos**:
```
1. Login al sistema
2. Agregar "Cien Años de Soledad" (fiction) al carrito
3. Realizar pedido
4. Verificar en consola que aparecen logs de todos los servicios
```

**Resultado Esperado**:
```
✅ [FACTURACION] Factura generada
✅ [INVENTARIO] Stock actualizado
✅ [INVENTARIO_FISICO] Orden preparada
✅ [REPARTIDOR] Entrega programada
✅ [NOTIFICACIONES] Email enviado
✅ [REGISTRO] Auditoría guardada
✅ [MONITOREO] Métricas actualizadas
✅ [ANALITICA] Datos registrados
```

### Caso 2: Segmentación por Categoría (Topic Exchange)

**Objetivo**: Verificar que routing keys con patrones funcionan correctamente

**Pasos**:
```
1. Realizar pedido con categoría "fiction"
2. Verificar en RabbitMQ UI la cola "analitica.cola"
3. Ver que el mensaje tiene routing key "analitica.compra.fiction"
```

**Resultado Esperado**:
- Cola `analitica.cola` recibe mensaje con routing key que coincide con pattern `analitica.#`
- Mensaje contiene metadata con categoría correcta

### Caso 3: Broadcast (Fanout Exchange)

**Objetivo**: Verificar que fanout envía a todas las colas

**Pasos**:
```
1. Realizar cualquier pedido
2. Verificar en RabbitMQ UI que TODAS estas colas recibieron mensaje:
   - notificaciones.cola
   - registro.cola
   - monitoreo.cola
   - analitica-replicada.cola
```

**Resultado Esperado**:
- Las 4 colas reciben el mismo mensaje
- Sin routing key específica

### Caso 4: Reintentos y DLQ

**Objetivo**: Verificar manejo de errores con reintentos

**Modificación temporal en `consumer.py`**:
```python
def _process_facturacion(self, message: dict, routing_key: str) -> bool:
    # Simular fallo
    if message.get('orderId') == 'test-fail':
        raise Exception("Fallo simulado")
    # ... resto del código
```

**Pasos**:
```
1. Crear orden con order_id = 'test-fail'
2. Observar en consola los 3 reintentos
3. Verificar en RabbitMQ UI que mensaje llega a dlq.facturacion.cola
```

**Resultado Esperado**:
```
⚠️ [FACTURACION] Reintentando pedido (intento 1/3)
⚠️ [FACTURACION] Reintentando pedido (intento 2/3)
⚠️ [FACTURACION] Reintentando pedido (intento 3/3)
❌ [FACTURACION] Max retries alcanzado, enviando a DLQ
```

### Caso 5: Idempotencia

**Objetivo**: Verificar que mensajes duplicados son ignorados

**Pasos**:
```
1. Realizar un pedido
2. En RabbitMQ UI, manualmente republicar el mismo mensaje
3. Observar logs del consumer
```

**Resultado Esperado**:
```
📥 [FACTURACION] Procesando pedido ABC123
✅ [FACTURACION] Pedido procesado exitosamente
[FACTURACION] Mensaje duplicado ignorado: ABC123 (correlationId: xxx)
```

### Caso 6: Trazabilidad con correlationId

**Objetivo**: Seguir una orden a través de todos los servicios

**Pasos**:
```
1. Realizar pedido
2. Copiar el correlationId de los logs
3. Buscar en logs/app.log todas las líneas con ese correlationId
```

**Resultado Esperado**:
```bash
grep "correlation-id-aqui" logs/app.log
```
Debe mostrar entradas de todos los servicios procesando la misma orden.

### Caso 7: Enrutamiento por Región

**Objetivo**: Verificar que repartidores reciben según región

**En `catalog_window.py`, modificar región temporalmente**:
```python
order_data = {
    # ...
    'region': 'medellin',  # Cambiar a diferentes regiones
}
```

**Resultados Esperados**:
- `region: 'bogota'` → Solo `repartidor.region.bogota.cola` recibe
- `region: 'medellin'` → Solo `repartidor.region.nacional.cola` recibe (por pattern `#`)

## 📊 Monitoreo y Observabilidad

### Logs

Los logs se guardan en `logs/app.log` con el siguiente formato:

```
2025-10-23 14:30:15 - BookStore - INFO - PEDIDO CREADO - ID: abc123 | Usuario: user@email.com | Total: $45,000 | Exchange: AUTOMATICO
2025-10-23 14:30:15 - BookStore - INFO - MENSAJE ENVIADO - Exchange: pedido.directo | Routing Key: pedido.facturacion → pedido.facturacion.cola
```

### Métricas en RabbitMQ UI

Navegar a http://localhost:15672 y verificar:

1. **Overview**:
   - Message rates (publicados/entregados/acknowledged)
   - Queued messages

2. **Exchanges**:
   - Ver `pedido.directo`, `compra.segmentada`, `compra.difusion`
   - Click en cada uno para ver bindings

3. **Queues**:
   - Estado de todas las colas
   - Mensajes ready, unacked, total
   - Click en "Get Messages" para inspeccionar

4. **Connections**:
   - Conexiones activas de publisher y consumers

## 🔧 Estructura del Proyecto

```
sistema-ventas-libros/
├── config/
│   └── rabbitmq_config.py      # Configuración de exchanges, queues, routing keys
├── database/
│   ├── db_manager.py            # Gestor de base de datos SQLite
│   └── users.db                 # Base de datos (creada automáticamente)
├── gui/
│   ├── login_window.py          # Ventana de login/registro
│   └── catalog_window.py        # Ventana de catálogo (SIN selección de exchange)
├── models/
│   ├── user.py                  # Modelo de usuario con bcrypt
│   └── order.py                 # Modelo de pedido
├── rabbitmq/
│   ├── publisher.py             # Publisher con lógica de enrutamiento automático
│   └── consumer.py              # Consumers con idempotencia y retry
├── utils/
│   └── logger.py                # Sistema de logging personalizado
├── logs/
│   └── app.log                  # Logs de aplicación
├── main.py                      # Punto de entrada principal
├── requirements.txt             # Dependencias Python
├── .env.example                 # Ejemplo de variables de entorno
└── README.md                    # Esta documentación
```

## 📦 Formato de Mensajes

### Mensaje Estándar

```json
{
  "orderId": "abc12345",
  "customerId": "usuario@email.com",
  "items": [
    {
      "title": "Cien Años de Soledad",
      "quantity": 2,
      "price": 45000
    }
  ],
  "total": 90000,
  "timestamp": "2025-10-23T14:30:15.123456",
  "correlationId": "550e8400-e29b-41d4-a716-446655440000",
  "metadata": {
    "source": "backend",
    "version": "1.0",
    "category": "fiction",
    "region": "bogota"
  },
  "service": "facturacion"
}
```

## 🛠️ Comandos Útiles

### RabbitMQ

```bash
# Ver estado
sudo rabbitmqctl status

# Listar virtual hosts
sudo rabbitmqctl list_vhosts

# Listar colas en virtual host
sudo rabbitmqctl list_queues -p libros

# Listar exchanges
sudo rabbitmqctl list_exchanges -p libros

# Purgar una cola
sudo rabbitmqctl purge_queue pedido.facturacion.cola -p libros

# Reset completo (CUIDADO: borra todo)
sudo rabbitmqctl stop_app
sudo rabbitmqctl reset
sudo rabbitmqctl start_app
```

### Python

```bash
# Activar entorno virtual
source venv/bin/activate

# Instalar/actualizar dependencias
pip install -r requirements.txt --upgrade

# Ver logs en tiempo real
tail -f logs/app.log

# Limpiar archivos Python compilados
find . -type d -name __pycache__ -exec rm -rf {} +
```

## 🐛 Troubleshooting

### Error: "Connection refused" al iniciar

**Problema**: RabbitMQ no está corriendo

**Solución**:
```bash
sudo systemctl start rabbitmq-server
sudo systemctl status rabbitmq-server
```

### Error: "Virtual host 'libros' not found"

**Problema**: Virtual host no creado

**Solución**:
```bash
sudo rabbitmqctl add_vhost libros
sudo rabbitmqctl set_permissions -p libros guest ".*" ".*" ".*"
```

### Los consumers no reciben mensajes

**Problema**: Bindings no configurados correctamente

**Solución**:
1. Verificar en RabbitMQ UI que los bindings existen
2. Reiniciar la aplicación para recrear configuración:
```bash
python main.py
```

### Mensajes quedan en "Unacked"

**Problema**: Consumer falló sin hacer ack/nack

**Solución**:
1. Revisar logs para ver el error
2. Los mensajes volverán a "Ready" cuando el consumer se desconecte
3. Verificar que el callback del consumer retorna True/False correctamente

### DLQ se llena de mensajes

**Problema**: Un servicio está fallando consistentemente

**Solución**:
1. Revisar logs para identificar el error
2. Corregir el bug en el consumer
3. Republicar mensajes de DLQ manualmente:
```python
# Script para republicar desde DLQ
# Ver sección "Scripts Útiles" abajo
```

## 📚 Scripts Útiles

### Republicar mensajes desde DLQ

Crear archivo `scripts/republish_dlq.py`:

```python
import pika
import json
from config.rabbitmq_config import RabbitMQConfig

def republish_from_dlq(dlq_name, target_queue):
    config = RabbitMQConfig()
    connection = config.get_connection()
    channel = connection.channel()
    
    method_frame, header_frame, body = channel.basic_get(dlq_name)
    
    if method_frame:
        print(f"Republicando mensaje a {target_queue}")
        channel.basic_publish(
            exchange='',
            routing_key=target_queue,
            body=body
        )
        channel.basic_ack(method_frame.delivery_tag)
        print("✅ Mensaje republicado")
    else:
        print("No hay mensajes en DLQ")
    
    connection.close()

# Uso
republish_from_dlq('dlq.facturacion.cola', 'pedido.facturacion.cola')
```

### Monitor de colas en tiempo real

Crear archivo `scripts/monitor_queues.py`:

```python
import pika
import time
from config.rabbitmq_config import RabbitMQConfig

def monitor_queues():
    config = RabbitMQConfig()
    
    while True:
        connection = config.get_connection()
        channel = connection.channel()
        
        print("\n" + "="*60)
        print("📊 ESTADO DE COLAS")
        print("="*60)
        
        for queue_name in config.QUEUES.values():
            if isinstance(queue_name, dict):
                queue_name = queue_name['name']
            
            queue_state = channel.queue_declare(queue_name, passive=True)
            message_count = queue_state.method.message_count
            
            status = "✅" if message_count == 0 else f"📦 {message_count}"
            print(f"{status} {queue_name}")
        
        connection.close()
        time.sleep(5)

monitor_queues()
```

## 🔐 Seguridad

### Producción

Para producción, CAMBIAR las credenciales por defecto:

```bash
# Crear usuario específico
sudo rabbitmqctl add_user appuser strong_password_here
sudo rabbitmqctl set_permissions -p libros appuser ".*" ".*" ".*"

# Eliminar permisos de guest remoto
sudo rabbitmqctl clear_permissions -p libros guest
```

Actualizar `.env`:
```
RABBITMQ_USER=appuser
RABBITMQ_PASS=strong_password_here
```

### Base de Datos

Las contraseñas se almacenan con bcrypt (factor de trabajo 12).

## 📈 Mejoras Futuras

- [ ] Configurar clustering de RabbitMQ para alta disponibilidad
- [ ] Implementar circuit breaker para servicios externos
- [ ] Agregar métricas de Prometheus
- [ ] Implementar rate limiting por cliente
- [ ] Agregar webhooks para notificaciones en tiempo real
- [ ] Dashboard web para monitoreo de pedidos
- [ ] API REST para integraciones externas

## 📄 Licencia

Este proyecto es de código abierto para fines educativos.

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el repositorio
2. Crear rama feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📞 Soporte

Para preguntas o problemas:
- Abrir un issue en GitHub
- Revisar logs en `logs/app.log`
- Verificar RabbitMQ UI en http://localhost:15672

---

**Desarrollado con ❤️ usando Python, PyQt5 y RabbitMQ**