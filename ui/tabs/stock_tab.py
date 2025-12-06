"""
Tab de Stock - Visualiza y gestiona el inventario.
Incluye funciones de recálculo y cierre de periodo.
"""

from PyQt5 import QtWidgets, QtCore, QtGui
import pandas as pd

from config.settings import STOCK_HEADERS, BASE_PROJECTS_DIR
from utils.excel_utils import open_file_with_default_app


class StockTab(QtWidgets.QWidget):
    """
    Tab para visualización y gestión de stock.
    """
    
    def __init__(self, stock_manager):
        super().__init__()
        self.stock_manager = stock_manager
        
        self._setup_ui()
        self._connect_signals()
        self.refresh_table()
    
    def _setup_ui(self):
        """Configura la interfaz del tab."""
        main_layout = QtWidgets.QVBoxLayout(self)
        
        # --- Top bar: Botones de acción ---
        top_layout = QtWidgets.QHBoxLayout()
        
        self.btn_refresh = QtWidgets.QPushButton("Refrescar Tabla")
        self.btn_recalculate = QtWidgets.QPushButton("🔄 Recalcular Stock desde Movimientos")
        self.btn_open_files = QtWidgets.QPushButton("Abrir Archivos de Stock (para editar)")
        self.btn_close_period = QtWidgets.QPushButton("Cerrar Periodo")
        
        # Estilos especiales para botones importantes
        self.btn_recalculate.setStyleSheet(
            "background: #28a745; color: white; font-weight: bold;"
        )
        self.btn_close_period.setStyleSheet(
            "background: #e53e3e; color: white;"
        )
        
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_recalculate)
        top_layout.addWidget(self.btn_open_files)
        top_layout.addStretch()
        top_layout.addWidget(self.btn_close_period)
        
        main_layout.addLayout(top_layout)
        
        # --- Info label ---
        info = QtWidgets.QLabel(
            "Aquí se muestra el inventario de 'STOCK_MAESTRO.xlsx'.\n"
            "• Para añadir/editar productos, unidades o alias: usa 'Abrir Archivos de Stock'\n"
            "• Si modificaste CANTIDAD_INICIAL o cantidades en Excel: usa 'Recalcular Stock'"
        )
        info.setStyleSheet("font-style: italic; color: #555; font-weight: 400;")
        main_layout.addWidget(info)
        
        # --- Tabla de stock ---
        self.table = QtWidgets.QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        main_layout.addWidget(self.table)
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.btn_refresh.clicked.connect(self.refresh_table)
        self.btn_recalculate.clicked.connect(self.recalculate_stock)
        self.btn_open_files.clicked.connect(self.open_stock_files)
        self.btn_close_period.clicked.connect(self.close_period)
    
    def refresh_table(self):
        """Recarga el DataFrame del manager y repuebla la tabla."""
        self.stock_manager.refresh()
        df = self.stock_manager.get_stock_df()
        
        if df.empty:
            self.table.setRowCount(0)
            self.table.setColumnCount(len(STOCK_HEADERS))
            self.table.setHorizontalHeaderLabels(STOCK_HEADERS)
            return
        
        self.table.setRowCount(df.shape[0])
        self.table.setColumnCount(df.shape[1])
        
        # Asegurar que los headers sean strings
        header_labels = [str(col) for col in df.columns]
        self.table.setHorizontalHeaderLabels(header_labels)
        
        # Llenar la tabla
        for r in range(df.shape[0]):
            for c in range(df.shape[1]):
                val = df.iat[r, c]
                item = QtWidgets.QTableWidgetItem(str(val))
                
                # Alinear números a la derecha
                if df.columns[c] in ("CANTIDAD_INICIAL", "ENTRADAS", "SALIDAS", "STOCK_ACTUAL"):
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    
                    # Colorear stock actual según nivel
                    if df.columns[c] == "STOCK_ACTUAL":
                        stock_val = pd.to_numeric(val, errors='coerce')
                        if pd.notna(stock_val):
                            if stock_val < 0:
                                # Rojo fuerte para stock negativo
                                item.setBackground(QtGui.QColor(255, 128, 128))
                            elif stock_val < 100:
                                # Naranja claro para stock bajo
                                item.setBackground(QtGui.QColor(255, 224, 178))
                
                self.table.setItem(r, c, item)
        
        self.table.resizeColumnsToContents()
    
    def recalculate_stock(self):
        """Ejecuta el recálculo de stock desde todos los movimientos."""
        res = QtWidgets.QMessageBox.question(
            self,
            "Confirmar Recálculo",
            "¿Deseas recalcular el stock desde TODOS los movimientos?\n\n"
            "Esto hará lo siguiente:\n"
            "• Leerá todos los archivos de Salidas y Entradas\n"
            "• Recalculará las columnas ENTRADAS y SALIDAS\n"
            "• Mantendrá CANTIDAD_INICIAL como está\n"
            "• Recalculará STOCK_ACTUAL = CANTIDAD_INICIAL + ENTRADAS - SALIDAS\n\n"
            "Esto es útil si modificaste manualmente:\n"
            "- CANTIDAD_INICIAL en STOCK_MAESTRO.xlsx\n"
            "- Cantidades en los archivos de movimientos (por devoluciones, etc.)\n\n"
            "¿Continuar?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        # Crear diálogo de progreso
        progress_dialog = QtWidgets.QProgressDialog(
            "Recalculando stock...", 
            None, 
            0, 
            0, 
            self
        )
        progress_dialog.setWindowTitle("Recálculo en Proceso")
        progress_dialog.setWindowModality(QtCore.Qt.WindowModal)
        progress_dialog.setCancelButton(None)
        progress_dialog.setMinimumDuration(0)
        progress_dialog.show()
        QtWidgets.QApplication.processEvents()
        
        def update_progress(msg):
            progress_dialog.setLabelText(msg)
            QtWidgets.QApplication.processEvents()
        
        try:
            success, message = self.stock_manager.recalculate_stock_from_movements(
                progress_callback=update_progress
            )
            progress_dialog.close()
            
            if success:
                self.refresh_table()
                QtWidgets.QMessageBox.information(
                    self, 
                    "Recálculo Exitoso", 
                    message
                )
            else:
                QtWidgets.QMessageBox.critical(
                    self, 
                    "Error en Recálculo", 
                    message
                )
        
        except Exception as e:
            progress_dialog.close()
            QtWidgets.QMessageBox.critical(
                self, 
                "Error", 
                f"No se pudo recalcular el stock:\n{e}"
            )
    
    def open_stock_files(self):
        """Abre la carpeta de archivos maestros para edición manual."""
        open_file_with_default_app(BASE_PROJECTS_DIR)
        
        QtWidgets.QMessageBox.information(
            self,
            "Abriendo Carpeta",
            f"Se abrió la carpeta '{BASE_PROJECTS_DIR}'.\n\n"
            "Edita los archivos necesarios, luego:\n"
            "• Presiona 'Refrescar Tabla' para ver cambios en alias/productos\n"
            "• Presiona 'Recalcular Stock' si modificaste CANTIDAD_INICIAL o "
            "cantidades en movimientos"
        )
    
    def close_period(self):
        """Ejecuta el cierre de periodo."""
        res = QtWidgets.QMessageBox.question(
            self,
            "Confirmar Cierre de Periodo",
            "¿Estás seguro de que deseas cerrar el periodo?\n\n"
            "Esto hará lo siguiente:\n"
            "1. 'STOCK_ACTUAL' se copiará a 'CANTIDAD_INICIAL'.\n"
            "2. 'ENTRADAS' y 'SALIDAS' se resetearán a 0.\n"
            "3. Se creará un archivo de respaldo (.xlsx) en 'projects/backups_stock'.\n\n"
            "Esta acción no se puede deshacer.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        try:
            self.stock_manager.close_period()
            self.refresh_table()
            QtWidgets.QMessageBox.information(
                self,
                "Éxito",
                "Cierre de periodo completado.\n¡El archivo de respaldo ha sido creado!"
            )
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"No se pudo cerrar el periodo:\n{e}"
            )