"""
Modelo de Orden/Pedido
Define la estructura de los pedidos en el sistema
"""

from dataclasses import dataclass, field
from typing import List, Dict
from datetime import datetime
import uuid

@dataclass
class BookItem:
    """Item individual de libro en el pedido"""
    title: str
    author: str = ""
    price: float = 0.0
    quantity: int = 1
    
    @property
    def subtotal(self) -> float:
        return self.price * self.quantity


@dataclass
class Order:
    """Modelo de pedido"""
    user_email: str
    books: List[BookItem] = field(default_factory=list)
    order_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    exchange_type: str = "direct"
    category: str = "general"
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.now)
    
    @property
    def total(self) -> float:
        """Calcular total del pedido"""
        return sum(book.subtotal for book in self.books)
    
    def to_dict(self) -> Dict:
        """Convertir pedido a diccionario para RabbitMQ"""
        return {
            'order_id': self.order_id,
            'user_email': self.user_email,
            'books': [
                {
                    'title': book.title,
                    'author': book.author,
                    'price': book.price,
                    'quantity': book.quantity
                }
                for book in self.books
            ],
            'total': self.total,
            'exchange_type': self.exchange_type,
            'category': self.category,
            'status': self.status,
            'timestamp': self.created_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Order':
        """Crear pedido desde diccionario"""
        books = [
            BookItem(
                title=b['title'],
                author=b.get('author', ''),
                price=b['price'],
                quantity=b['quantity']
            )
            for b in data.get('books', [])
        ]
        
        return cls(
            order_id=data.get('order_id'),
            user_email=data['user_email'],
            books=books,
            exchange_type=data.get('exchange_type', 'direct'),
            category=data.get('category', 'general'),
            status=data.get('status', 'pending')
        )