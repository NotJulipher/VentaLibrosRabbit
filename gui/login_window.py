from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox, QTabWidget)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from models.user import UserManager

class LoginWindow(QWidget):
    """Ventana de Login/Registro"""
    
    login_successful = pyqtSignal(object)  # Señal con el usuario autenticado
    
    def __init__(self):
        super().__init__()
        self.user_manager = UserManager()
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle('Sistema de Ventas de Libros - Login')
        self.setGeometry(100, 100, 500, 400)
        self.setStyleSheet("""
            QWidget {
                background-color: #f0f0f0;
            }
            QLineEdit {
                padding: 10px;
                border: 2px solid #ddd;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton {
                padding: 12px;
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QLabel {
                font-size: 13px;
            }
        """)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(40, 40, 40, 40)
        
        # Título
        title = QLabel('📚 Sistema de Ventas de Libros')
        title.setAlignment(Qt.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)
        
        # Tabs para Login/Registro
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 2px solid #ddd;
                border-radius: 5px;
                background: white;
            }
            QTabBar::tab {
                background: #e0e0e0;
                padding: 10px 20px;
                margin-right: 5px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background: white;
                font-weight: bold;
            }
        """)
        
        # Tab Login
        login_tab = self.create_login_tab()
        self.tabs.addTab(login_tab, 'Iniciar Sesión')
        
        # Tab Registro
        register_tab = self.create_register_tab()
        self.tabs.addTab(register_tab, 'Registrarse')
        
        main_layout.addWidget(self.tabs)
        self.setLayout(main_layout)
    
    def create_login_tab(self):
        """Crear tab de login"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Email
        layout.addWidget(QLabel('Correo Electrónico:'))
        self.login_email = QLineEdit()
        self.login_email.setPlaceholderText('usuario@ejemplo.com')
        layout.addWidget(self.login_email)
        
        # Password
        layout.addWidget(QLabel('Contraseña:'))
        self.login_password = QLineEdit()
        self.login_password.setEchoMode(QLineEdit.Password)
        self.login_password.setPlaceholderText('********')
        layout.addWidget(self.login_password)
        
        # Botón Login
        login_btn = QPushButton('🔐 Iniciar Sesión')
        login_btn.clicked.connect(self.handle_login)
        layout.addWidget(login_btn)
        
        # Enter key trigger
        self.login_password.returnPressed.connect(self.handle_login)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_register_tab(self):
        """Crear tab de registro"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Email
        layout.addWidget(QLabel('Correo Electrónico:'))
        self.register_email = QLineEdit()
        self.register_email.setPlaceholderText('usuario@ejemplo.com')
        layout.addWidget(self.register_email)
        
        # Password
        layout.addWidget(QLabel('Contraseña:'))
        self.register_password = QLineEdit()
        self.register_password.setEchoMode(QLineEdit.Password)
        self.register_password.setPlaceholderText('Mínimo 6 caracteres')
        layout.addWidget(self.register_password)
        
        # Confirm Password
        layout.addWidget(QLabel('Confirmar Contraseña:'))
        self.register_confirm = QLineEdit()
        self.register_confirm.setEchoMode(QLineEdit.Password)
        self.register_confirm.setPlaceholderText('Repetir contraseña')
        layout.addWidget(self.register_confirm)
        
        # Botón Registro
        register_btn = QPushButton('📝 Registrarse')
        register_btn.clicked.connect(self.handle_register)
        layout.addWidget(register_btn)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def handle_login(self):
        """Manejar inicio de sesión"""
        email = self.login_email.text().strip()
        password = self.login_password.text()
        
        if not email or not password:
            QMessageBox.warning(self, 'Error', 'Por favor complete todos los campos')
            return
        
        success, user = self.user_manager.authenticate_user(email, password)
        
        if success:
            QMessageBox.information(self, 'Éxito', f'¡Bienvenido {email}!')
            self.login_successful.emit(user)
            self.close()
        else:
            QMessageBox.critical(self, 'Error', 'Credenciales incorrectas')
            self.login_password.clear()
    
    def handle_register(self):
        """Manejar registro de usuario"""
        email = self.register_email.text().strip()
        password = self.register_password.text()
        confirm = self.register_confirm.text()
        
        if not email or not password or not confirm:
            QMessageBox.warning(self, 'Error', 'Por favor complete todos los campos')
            return
        
        if password != confirm:
            QMessageBox.warning(self, 'Error', 'Las contraseñas no coinciden')
            return
        
        if len(password) < 6:
            QMessageBox.warning(self, 'Error', 'La contraseña debe tener al menos 6 caracteres')
            return
        
        success, message = self.user_manager.register_user(email, password)
        
        if success:
            QMessageBox.information(self, 'Éxito', message)
            self.tabs.setCurrentIndex(0)  # Cambiar a tab de login
            self.login_email.setText(email)
            self.register_email.clear()
            self.register_password.clear()
            self.register_confirm.clear()
        else:
            QMessageBox.critical(self, 'Error', message)