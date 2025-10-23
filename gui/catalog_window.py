from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QListWidget, QListWidgetItem,
                             QMessageBox, QSpinBox, QComboBox, QGroupBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import uuid
from datetime import datetime

class CatalogWindow(QMainWindow):
    """Ventana principal del catálogo de libros"""
    
    # Solo emitimos order_data - el backend decide el routing
    order_created = pyqtSignal(dict)
    
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.cart = []
        self.books_catalog = self.create_catalog()
        self.init_ui()
    
    def create_catalog(self):
        """Catálogo de libros por categorías"""
        return {
            'fiction': [
                {'id': 1, 'title': 'Cien Años de Soledad', 'author': 'Gabriel García Márquez', 'price': 45000},
                {'id': 2, 'title': '1984', 'author': 'George Orwell', 'price': 38000},
                {'id': 3, 'title': 'El Principito', 'author': 'Antoine de Saint-Exupéry', 'price': 25000},
            ],
            'science': [
                {'id': 4, 'title': 'Breve Historia del Tiempo', 'author': 'Stephen Hawking', 'price': 52000},
                {'id': 5, 'title': 'El Gen Egoísta', 'author': 'Richard Dawkins', 'price': 48000},
                {'id': 6, 'title': 'Cosmos', 'author': 'Carl Sagan', 'price': 55000},
            ],
            'technology': [
                {'id': 7, 'title': 'Python Crash Course', 'author': 'Eric Matthes', 'price': 65000},
                {'id': 8, 'title': 'Clean Code', 'author': 'Robert C. Martin', 'price': 70000},
                {'id': 9, 'title': 'Design Patterns', 'author': 'Gang of Four', 'price': 75000},
            ]
        }
    
    def init_ui(self):
        self.setWindowTitle(f'Catálogo de Libros - {self.user.email}')
        self.setGeometry(100, 100, 1000, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout()
        
        # Panel izquierdo - Catálogo
        left_panel = self.create_catalog_panel()
        main_layout.addWidget(left_panel, 2)
        
        # Panel derecho - Carrito
        right_panel = self.create_cart_panel()
        main_layout.addWidget(right_panel, 1)
        
        central_widget.setLayout(main_layout)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton#add_btn {
                background-color: #2196F3;
                color: white;
            }
            QPushButton#add_btn:hover {
                background-color: #1976D2;
            }
            QPushButton#order_btn {
                background-color: #4CAF50;
                color: white;
                font-size: 15px;
            }
            QPushButton#order_btn:hover {
                background-color: #45a049;
            }
            QPushButton#clear_btn {
                background-color: #f44336;
                color: white;
            }
            QPushButton#clear_btn:hover {
                background-color: #da190b;
            }
            QListWidget {
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
            }
            QComboBox, QSpinBox {
                padding: 8px;
                border: 2px solid #ddd;
                border-radius: 5px;
            }
        """)
    
    def create_catalog_panel(self):
        """Panel del catálogo de libros"""
        group = QGroupBox('📚 Catálogo de Libros')
        layout = QVBoxLayout()
        
        # Selector de categoría
        cat_layout = QHBoxLayout()
        cat_layout.addWidget(QLabel('Categoría:'))
        self.category_combo = QComboBox()
        self.category_combo.addItems(['fiction', 'science', 'technology'])
        self.category_combo.currentTextChanged.connect(self.load_books)
        cat_layout.addWidget(self.category_combo)
        cat_layout.addStretch()
        layout.addLayout(cat_layout)
        
        # Lista de libros
        self.books_list = QListWidget()
        self.books_list.itemClicked.connect(self.select_book)
        layout.addWidget(self.books_list)
        
        # Controles de cantidad
        controls_layout = QHBoxLayout()
        controls_layout.addWidget(QLabel('Cantidad:'))
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        self.quantity_spin.setMaximum(10)
        controls_layout.addWidget(self.quantity_spin)
        
        add_btn = QPushButton('➕ Agregar al Carrito')
        add_btn.setObjectName('add_btn')
        add_btn.clicked.connect(self.add_to_cart)
        controls_layout.addWidget(add_btn)
        
        layout.addLayout(controls_layout)
        
        group.setLayout(layout)
        self.load_books('fiction')
        return group
    
    def create_cart_panel(self):
        """Panel del carrito de compras"""
        group = QGroupBox('🛒 Carrito de Compras')
        layout = QVBoxLayout()
        
        # Lista del carrito
        self.cart_list = QListWidget()
        layout.addWidget(self.cart_list)
        
        # Total
        self.total_label = QLabel('Total: $0')
        self.total_label.setAlignment(Qt.AlignRight)
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.total_label.setFont(font)
        layout.addWidget(self.total_label)
        
        # Info de procesamiento
        info_label = QLabel(
            '📦 Al realizar el pedido, se procesará\n'
            'automáticamente en nuestros sistemas:\n'
            '• Facturación\n'
            '• Inventario\n'
            '• Logística\n'
            '• Notificaciones'
        )
        info_label.setStyleSheet("""
            QLabel {
                background-color: #e3f2fd;
                padding: 10px;
                border-radius: 5px;
                border: 1px solid #90caf9;
                font-size: 12px;
            }
        """)
        layout.addWidget(info_label)
        
        # Botones de acción
        order_btn = QPushButton('📦 Realizar Pedido')
        order_btn.setObjectName('order_btn')
        order_btn.clicked.connect(self.create_order)
        layout.addWidget(order_btn)
        
        clear_btn = QPushButton('🗑️ Limpiar Carrito')
        clear_btn.setObjectName('clear_btn')
        clear_btn.clicked.connect(self.clear_cart)
        layout.addWidget(clear_btn)
        
        layout.addStretch()
        group.setLayout(layout)
        return group
    
    def load_books(self, category):
        """Cargar libros por categoría"""
        self.books_list.clear()
        books = self.books_catalog.get(category, [])
        
        for book in books:
            item_text = f"{book['title']}\n{book['author']} - ${book['price']:,}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, book)
            self.books_list.addItem(item)
    
    def select_book(self, item):
        """Seleccionar libro"""
        self.books_list.setCurrentItem(item)
    
    def add_to_cart(self):
        """Agregar libro al carrito"""
        current_item = self.books_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, 'Advertencia', 'Seleccione un libro')
            return
        
        book = current_item.data(Qt.UserRole)
        quantity = self.quantity_spin.value()
        
        cart_item = {
            'book': book,
            'quantity': quantity,
            'subtotal': book['price'] * quantity
        }
        
        self.cart.append(cart_item)
        self.update_cart_display()
        QMessageBox.information(self, 'Éxito', f'"{book["title"]}" agregado al carrito')
    
    def update_cart_display(self):
        """Actualizar visualización del carrito"""
        self.cart_list.clear()
        total = 0
        
        for item in self.cart:
            book = item['book']
            text = f"{book['title']} x{item['quantity']}\n${item['subtotal']:,}"
            self.cart_list.addItem(text)
            total += item['subtotal']
        
        self.total_label.setText(f'Total: ${total:,} COP')
    
    def create_order(self):
        """Crear pedido - el backend maneja todo el routing"""
        if not self.cart:
            QMessageBox.warning(self, 'Advertencia', 'El carrito está vacío')
            return
        
        order_id = str(uuid.uuid4())[:8]
        category = self.category_combo.currentText()
        
        order_data = {
            'order_id': order_id,
            'user_email': self.user.email,
            'books': [
                {
                    'title': item['book']['title'],
                    'quantity': item['quantity'],
                    'price': item['book']['price']
                }
                for item in self.cart
            ],
            'total': sum(item['subtotal'] for item in self.cart),
            'category': category,
            'region': 'bogota',  # Podría venir de perfil de usuario
            'timestamp': datetime.now().isoformat()
        }
        
        # Solo emitir la orden - el backend decide el routing
        self.order_created.emit(order_data)
        
        # Limpiar carrito
        self.clear_cart()
        
        QMessageBox.information(
            self, 
            'Pedido Creado', 
            f'✅ Pedido #{order_id}\n'
            f'Total: ${order_data["total"]:,} COP\n\n'
            f'Su pedido está siendo procesado por nuestros sistemas:\n'
            f'• Facturación\n'
            f'• Gestión de inventario\n'
            f'• Coordinación de entrega\n'
            f'• Notificaciones\n\n'
            f'Recibirá actualizaciones por correo.'
        )
    
    def clear_cart(self):
        """Limpiar carrito"""
        self.cart.clear()
        self.update_cart_display()