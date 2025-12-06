"""
Ventana principal de la aplicación.
ACTUALIZADO: Incluye pestaña de Gestión de Proyectos (Cierre y Arrastre).
"""

from PyQt5 import QtWidgets, QtCore

from config.settings import APP_TITLE, APP_WIDTH, APP_HEIGHT
from models.stock_manager import StockManager
from ui.tabs.registro_tab import RegistroTab
from ui.tabs.stock_tab import StockTab
from ui.tabs.ventas_tab import VentasTab
from ui.tabs.compras_tab import ComprasTab
from ui.tabs.cobranza_tab import CobranzaTab
from ui.tabs.deudas_pagadas_tab import DeudasPagadasTab
from ui.tabs.gestion_proyectos_tab import GestionProyectosTab
from ui.styles.qss_styles import LIGHT_THEME, DARK_THEME, BANNER_LIGHT, BANNER_DARK


class MainWindow(QtWidgets.QMainWindow):
    """
    Ventana principal de la aplicación.
    """
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(APP_WIDTH, APP_HEIGHT)
        self.setWindowIcon(
            self.style().standardIcon(QtWidgets.QStyle.SP_ComputerIcon)
        )
        
        # Estado del tema
        self.is_dark = False
        
        # Aplicar tema inicial
        QtWidgets.qApp.setStyleSheet(LIGHT_THEME)
        
        # Crear el stock manager (compartido entre tabs)
        self.stock_manager = StockManager()
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        """Configura la interfaz principal."""
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)
        
        # --- Top bar: Banner + Botón de tema ---
        topbar = QtWidgets.QHBoxLayout()
        
        self.banner = QtWidgets.QLabel("📦 Pedidos — Sistema de Gestión Completo")
        self.banner.setObjectName("banner")
        self.banner.setStyleSheet(BANNER_LIGHT)
        
        topbar.addWidget(self.banner)
        topbar.addStretch()
        
        self.btn_toggle_theme = QtWidgets.QPushButton("🌙 Oscuro")
        self.btn_toggle_theme.setCheckable(True)
        self.btn_toggle_theme.setStyleSheet("padding: 5px 10px;")
        
        topbar.addWidget(self.btn_toggle_theme)
        layout.addLayout(topbar)
        
        # --- Tabs ---
        tabs = QtWidgets.QTabWidget()
        style = self.style()
        
        # Crear tabs
        self.tab_salidas = RegistroTab(mode="salidas", stock_manager=self.stock_manager)
        self.tab_entradas = RegistroTab(mode="entradas", stock_manager=self.stock_manager)
        self.tab_ventas = VentasTab()
        self.tab_compras = ComprasTab()
        self.tab_cobranza = CobranzaTab()
        self.tab_deudas_pagadas = DeudasPagadasTab()
        self.tab_gestion = GestionProyectosTab()  # NUEVA PESTAÑA
        self.tab_stock = StockTab(stock_manager=self.stock_manager)
        
        # Agregar tabs
        tabs.addTab(self.tab_salidas, "📤 Salidas")
        tabs.addTab(self.tab_entradas, "📥 Entradas")
        tabs.addTab(self.tab_ventas, "💰 Ventas")
        tabs.addTab(self.tab_compras, "🛒 Compras")
        tabs.addTab(self.tab_cobranza, "💳 Cobranza")
        tabs.addTab(self.tab_deudas_pagadas, "✅ Deudas Pagadas")
        tabs.addTab(self.tab_gestion, "🔄 Gestión")  # NUEVA
        tabs.addTab(self.tab_stock, "📊 Stock")
        
        # Agregar iconos (opcionales)
        tabs.setTabIcon(0, style.standardIcon(QtWidgets.QStyle.SP_ArrowUp))
        tabs.setTabIcon(1, style.standardIcon(QtWidgets.QStyle.SP_ArrowDown))
        tabs.setTabIcon(7, style.standardIcon(QtWidgets.QStyle.SP_DriveHDIcon))
        
        layout.addWidget(tabs)
        
        # --- Footer ---
        footer = QtWidgets.QHBoxLayout()
        footer.addStretch()
        
        version_label = QtWidgets.QLabel(
            "Sistema Completo v2.1 • Ventas • Compras • Cobranza • Arrastre de Deudas • Stock"
        )
        version_label.setStyleSheet(
            "font-size: 11px; font-weight: 400; color: #6c757d;"
        )
        
        footer.addWidget(version_label)
        layout.addLayout(footer)
    
    def _connect_signals(self):
        """Conecta las señales entre componentes."""
        # Botón de cambio de tema
        self.btn_toggle_theme.clicked.connect(self.toggle_dark_mode)
        
        # Conectar señales de actualización de stock
        self.tab_salidas.stock_updated.connect(self.tab_stock.refresh_table)
        self.tab_entradas.stock_updated.connect(self.tab_stock.refresh_table)
        
        # Conectar señales de ventas/compras
        self.tab_salidas.ventas_updated.connect(self.tab_ventas.refresh_table)
        self.tab_entradas.compras_updated.connect(self.tab_compras.refresh_table)
        
        # Conectar señales de cobranza
        self.tab_ventas.ventas_updated.connect(self.tab_cobranza.refresh_table)
        self.tab_cobranza.cobranza_updated.connect(self.tab_deudas_pagadas.refresh_table)
        
        # Conectar señales de gestión de proyectos
        self.tab_gestion.proyecto_cerrado.connect(self._on_proyecto_cerrado)
    
    def _on_proyecto_cerrado(self):
        """Maneja el evento de cierre de proyecto."""
        # Refrescar todas las pestañas para mostrar el nuevo proyecto
        self.tab_ventas.refresh_projects()
        self.tab_compras.refresh_projects()
        self.tab_cobranza.refresh_table()
        self.tab_deudas_pagadas.refresh_table()
    
    def toggle_dark_mode(self):
        """Alterna entre tema claro y oscuro."""
        self.is_dark = not self.is_dark
        
        if self.is_dark:
            # Aplicar tema oscuro
            QtWidgets.qApp.setStyleSheet(DARK_THEME)
            self.banner.setStyleSheet(BANNER_DARK)
            self.btn_toggle_theme.setText("☀️ Claro")
            self.btn_toggle_theme.setChecked(True)
        else:
            # Aplicar tema claro
            QtWidgets.qApp.setStyleSheet(LIGHT_THEME)
            self.banner.setStyleSheet(BANNER_LIGHT)
            self.btn_toggle_theme.setText("🌙 Oscuro")
            self.btn_toggle_theme.setChecked(False)