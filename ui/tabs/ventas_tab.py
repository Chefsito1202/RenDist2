"""
Tab de Ventas - Muestra resúmenes de ventas con campos de pago.
Permite marcar Efectivo, Depósito, Debe (✓, X o montos).
ACTUALIZADO: Forzar Generación preserva ediciones manuales (smart merge).
Control de sincronización para evitar duplicados.
"""

import os
from PyQt5 import QtWidgets, QtCore, QtGui
import pandas as pd

from models.project_manager import ProjectManager
from models.ventas_manager import VentasManager, VENTAS_HEADERS


class VentasTab(QtWidgets.QWidget):
    """
    Tab para visualización y gestión de ventas.
    """
    
    # Señal para notificar cambios
    ventas_updated = QtCore.pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.project_manager = ProjectManager()
        self.ventas_manager = None
        self.current_project = None
        
        self._setup_ui()
        self._connect_signals()
        self.refresh_projects()
    
    def _setup_ui(self):
        """Configura la interfaz del tab."""
        main_layout = QtWidgets.QVBoxLayout(self)
        
        # --- Top bar: Selector de proyectos ---
        top_layout = QtWidgets.QHBoxLayout()
        
        self.cb_projects = QtWidgets.QComboBox()
        self.btn_refresh = QtWidgets.QPushButton("Refrescar")
        self.btn_force_generate = QtWidgets.QPushButton("🔄 Forzar Generación")
        self.btn_force_generate.setStyleSheet("background: #ff9800; color: white; font-weight: bold;")
        self.btn_force_generate.setToolTip("Regenera ventas preservando ediciones en EFECTIVO/DEPÓSITO/DEBE")
        self.btn_sync_cobranza = QtWidgets.QPushButton("🔄 Sincronizar con Cobranza")
        self.btn_sync_cobranza.setStyleSheet("background: #28a745; color: white;")
        self.btn_open_file = QtWidgets.QPushButton("Abrir Excel")
        
        top_layout.addWidget(QtWidgets.QLabel("Proyecto:"))
        top_layout.addWidget(self.cb_projects)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_force_generate)
        top_layout.addWidget(self.btn_sync_cobranza)
        top_layout.addWidget(self.btn_open_file)
        top_layout.addStretch()
        
        main_layout.addLayout(top_layout)
        
        # --- Info ---
        info = QtWidgets.QLabel(
            "Resumen de ventas generado automáticamente desde Salidas.\n"
            "• Edita Efectivo/Depósito/Debe directamente en el Excel\n"
            "• Usa 'Sincronizar con Cobranza' para enviar deudas al sistema de cobranza\n"
            "• 'Forzar Generación' PRESERVA tus ediciones en EFECTIVO/DEPÓSITO/DEBE ✅"
        )
        info.setStyleSheet("font-style: italic; color: #555;")
        main_layout.addWidget(info)
        
        # --- Tabla de ventas ---
        self.table = QtWidgets.QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        main_layout.addWidget(self.table)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.cb_projects.currentIndexChanged.connect(self.on_project_changed)
        self.btn_refresh.clicked.connect(self.refresh_table)
        self.btn_force_generate.clicked.connect(self.force_generate_ventas)
        self.btn_sync_cobranza.clicked.connect(self.sync_to_cobranza)
        self.btn_open_file.clicked.connect(self.open_ventas_file)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos (solo archivos base, sin resúmenes)."""
        all_files = self.project_manager.list_projects("salidas")
        
        # Filtrar solo proyectos base (excluir VENTAS_, COBRANZA_, DEUDAS_PAGADAS_)
        projects = []
        for f in all_files:
            filename = f.upper()
            # Excluir archivos de resumen
            if not any(filename.startswith(prefix) for prefix in ['VENTAS_', 'COBRANZA_', 'DEUDAS_PAGADAS_']):
                projects.append(f)
        
        self.cb_projects.blockSignals(True)
        self.cb_projects.clear()
        
        if not projects:
            self.cb_projects.addItem("(ninguno)")
        else:
            for p in projects:
                # Quitar extensión .xlsx para mostrar
                project_name = p.replace(".xlsx", "") if p.endswith(".xlsx") else p
                self.cb_projects.addItem(project_name)
        
        self.cb_projects.blockSignals(False)
        
        # Cargar primer proyecto
        if projects:
            self.on_project_changed(0)
    
    def on_project_changed(self, index):
        """Maneja el cambio de proyecto."""
        project = self.cb_projects.currentText()
        
        if not project or project == "(ninguno)":
            self.current_project = None
            self.ventas_manager = None
            self.table.setRowCount(0)
            return
        
        self.current_project = project
        self.ventas_manager = VentasManager(project)
        self.refresh_table()
    
    def refresh_table(self):
        """Recarga la tabla de ventas."""
        if not self.ventas_manager:
            return
        
        df = self.ventas_manager.get_ventas_df()
        
        if df.empty:
            self.table.setRowCount(0)
            self.table.setColumnCount(len(VENTAS_HEADERS))
            self.table.setHorizontalHeaderLabels(VENTAS_HEADERS)
            self.status.showMessage("No hay ventas registradas")
            return
        
        self.table.setRowCount(df.shape[0])
        self.table.setColumnCount(df.shape[1])
        
        header_labels = [str(col) for col in df.columns]
        self.table.setHorizontalHeaderLabels(header_labels)
        
        # Llenar tabla
        for r in range(df.shape[0]):
            for c in range(df.shape[1]):
                val = df.iat[r, c]
                item = QtWidgets.QTableWidgetItem(str(val) if pd.notna(val) else "")
                
                # Alinear IMPORTE a la derecha
                if df.columns[c] == "IMPORTE":
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                
                # Colorear columnas de pago
                if df.columns[c] in ("EFECTIVO", "DEPÓSITO", "DEBE"):
                    val_str = str(val).strip().upper()
                    if val_str == "✓" or (val_str and val_str != "NAN"):
                        if df.columns[c] == "DEBE":
                            item.setBackground(QtCore.Qt.yellow)
                        else:
                            item.setBackground(QtCore.Qt.green)
                
                # Colorear columna SINCRONIZADO
                if df.columns[c] == "SINCRONIZADO":
                    val_str = str(val).strip().upper()
                    if "✓" in val_str:
                        item.setBackground(QtGui.QColor(200, 255, 200))  # Verde claro
                        item.setForeground(QtGui.QColor(0, 128, 0))  # Texto verde oscuro
                
                self.table.setItem(r, c, item)
        
        self.table.resizeColumnsToContents()
        self.status.showMessage(f"{len(df)} ventas | Proyecto: {self.current_project}")
    
    def force_generate_ventas(self):
        """
        Fuerza la generación de ventas PRESERVANDO ediciones manuales.
        Usa smart merge para mantener EFECTIVO/DEPÓSITO/DEBE.
        """
        if not self.ventas_manager or not self.current_project:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        # Obtener ruta del archivo de salidas
        salidas_file = self.project_manager.get_project_path("salidas", f"{self.current_project}.xlsx")
        
        # Verificar que existe
        if not os.path.exists(salidas_file):
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"No se encontró el archivo de salidas:\n{self.current_project}.xlsx\n\n"
                f"Verifica que el proyecto existe en la carpeta 'projects/salidas/'."
            )
            return
        
        # Confirmar con info sobre preservación
        res = QtWidgets.QMessageBox.question(
            self,
            "Confirmar Generación Inteligente",
            f"¿Regenerar las ventas para '{self.current_project}'?\n\n"
            f"🔄 REGENERACIÓN INTELIGENTE (Smart Merge):\n"
            f"✅ Ventas existentes: PRESERVA ediciones en EFECTIVO/DEPÓSITO/DEBE\n"
            f"✅ Ventas nuevas: Se agregan con campos vacíos\n"
            f"✅ Importes: Se actualizan según salidas actuales\n\n"
            f"Archivo origen: {self.current_project}.xlsx\n"
            f"Archivo destino: VENTAS_{self.current_project}.xlsx\n\n"
            f"¿Continuar?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        try:
            # Crear diálogo de progreso
            progress = QtWidgets.QProgressDialog(
                "Generando ventas (preservando ediciones)...", 
                None, 
                0, 
                0, 
                self
            )
            progress.setWindowTitle("Procesando")
            progress.setWindowModality(QtCore.Qt.WindowModal)
            progress.show()
            QtWidgets.QApplication.processEvents()
            
            # Usar el nuevo método de regeneración inteligente
            success, message, num_preserved, num_new = \
                self.ventas_manager.regenerate_ventas_preserving_edits(salidas_file)
            
            progress.close()
            
            if success:
                # Mensaje de éxito detallado
                QtWidgets.QMessageBox.information(
                    self,
                    "✅ Generación Exitosa",
                    f"{message}\n\n"
                    f"📝 Detalles:\n"
                    f"{'• ' + str(num_preserved) + ' ventas con ediciones PRESERVADAS ✅' if num_preserved > 0 else ''}\n"
                    f"{'• ' + str(num_new) + ' ventas NUEVAS agregadas 🆕' if num_new > 0 else ''}\n\n"
                    f"Tus ediciones en EFECTIVO/DEPÓSITO/DEBE están seguras.\n"
                    f"Solo las ventas nuevas tienen campos vacíos."
                )
                
                # Refrescar tabla
                self.refresh_table()
                self.ventas_updated.emit()
            else:
                QtWidgets.QMessageBox.critical(
                    self,
                    "Error",
                    f"No se pudieron generar las ventas:\n\n{message}"
                )
        
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"Error al generar ventas:\n{e}"
            )
    
    def sync_to_cobranza(self):
        """
        Sincroniza las ventas con deuda al sistema de cobranza.
        ACTUALIZADO: Solo sincroniza ventas nuevas (evita duplicados).
        """
        if not self.ventas_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        # Obtener ventas con deuda
        ventas_con_deuda = self.ventas_manager.get_ventas_con_deuda()
        
        if not ventas_con_deuda:
            QtWidgets.QMessageBox.information(
                self,
                "Sin Deudas",
                "No hay ventas con deuda para sincronizar."
            )
            return
        
        try:
            from models.cobranza_manager import CobranzaManager
            
            cobranza_mgr = CobranzaManager(self.current_project)
            
            # NUEVO: Filtrar solo ventas que NO están ya en cobranza
            ventas_nuevas = self._filtrar_ventas_no_sincronizadas(
                ventas_con_deuda, 
                cobranza_mgr
            )
            
            if not ventas_nuevas:
                QtWidgets.QMessageBox.information(
                    self,
                    "Ya Sincronizado",
                    f"Todas las ventas con deuda ya están en el sistema de cobranza.\n\n"
                    f"Total de ventas con DEBE: {len(ventas_con_deuda)}\n"
                    f"Ya sincronizadas: {len(ventas_con_deuda)}\n"
                    f"Nuevas por sincronizar: 0\n\n"
                    f"No se requiere sincronización."
                )
                return
            
            # Confirmar con información detallada
            res = QtWidgets.QMessageBox.question(
                self,
                "Confirmar Sincronización",
                f"Se sincronizarán ventas con deuda al sistema de Cobranza.\n\n"
                f"📊 RESUMEN:\n"
                f"• Total de ventas con DEBE: {len(ventas_con_deuda)}\n"
                f"• Ya sincronizadas anteriormente: {len(ventas_con_deuda) - len(ventas_nuevas)}\n"
                f"• Ventas NUEVAS a sincronizar: {len(ventas_nuevas)}\n\n"
                f"✅ Solo se sincronizarán las {len(ventas_nuevas)} ventas nuevas.\n"
                f"✅ No se duplicarán ventas ya existentes en cobranza.\n\n"
                f"¿Continuar?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
            )
            
            if res != QtWidgets.QMessageBox.Yes:
                return
            
            # Importar solo ventas nuevas
            success = cobranza_mgr.import_ventas_con_deuda(ventas_nuevas)
            
            if success:
                # NUEVO: Marcar las ventas como sincronizadas
                self.ventas_manager.marcar_ventas_como_sincronizadas(ventas_nuevas)
                
                QtWidgets.QMessageBox.information(
                    self,
                    "Sincronización Exitosa",
                    f"✅ {len(ventas_nuevas)} ventas nuevas sincronizadas con Cobranza.\n\n"
                    f"📊 Detalles:\n"
                    f"• Ventas con DEBE en archivo: {len(ventas_con_deuda)}\n"
                    f"• Ya estaban en cobranza: {len(ventas_con_deuda) - len(ventas_nuevas)}\n"
                    f"• Recién sincronizadas: {len(ventas_nuevas)}\n\n"
                    f"✅ Las ventas sincronizadas se marcaron con ✓\n"
                    f"Ve a la pestaña 'Cobranza' para gestionar los pagos."
                )
                
                # Refrescar tabla para mostrar las marcas de sincronización
                self.refresh_table()
                self.ventas_updated.emit()
            else:
                QtWidgets.QMessageBox.critical(
                    self,
                    "Error",
                    "No se pudo sincronizar con Cobranza."
                )
        
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"Error en sincronización:\n{e}"
            )
    
    def _filtrar_ventas_no_sincronizadas(self, ventas_con_deuda, cobranza_mgr):
        """
        Filtra las ventas que aún NO están en cobranza.
        Usa clave única: VENDEDOR + FECHA + CLIENTE + RUC
        
        Args:
            ventas_con_deuda (list): Ventas con deuda de Ventas
            cobranza_mgr (CobranzaManager): Manager de cobranza
            
        Returns:
            list: Solo ventas nuevas (no sincronizadas previamente)
        """
        # Leer cobranza actual
        df_cobranza = cobranza_mgr.get_cobranza_df()
        
        if df_cobranza.empty:
            # No hay nada en cobranza, todas son nuevas
            return ventas_con_deuda
        
        # Crear conjunto de claves únicas ya existentes en cobranza
        def make_key(row):
            """Crea clave única normalizada"""
            vendedor = str(row.get('VENDEDOR', '')).strip().upper()
            fecha = str(row.get('FECHA', '')).strip()
            cliente = str(row.get('CLIENTE', '')).strip().upper()
            ruc = str(row.get('RUC', '')).strip()
            return f"{vendedor}|{fecha}|{cliente}|{ruc}"
        
        # Claves ya existentes en cobranza (solo deudas activas, no pagadas)
        claves_existentes = set()
        for idx, row in df_cobranza.iterrows():
            # Solo contar deudas activas (PAGADO vacío o sin marca de arrastre)
            pagado = str(row.get('PAGADO', '')).strip().upper()
            if not pagado or pagado == 'NAN':
                claves_existentes.add(make_key(row))
        
        # Filtrar solo ventas nuevas
        ventas_nuevas = []
        for venta in ventas_con_deuda:
            key = make_key(venta)
            if key not in claves_existentes:
                ventas_nuevas.append(venta)
        
        return ventas_nuevas
    
    def open_ventas_file(self):
        """Abre el archivo de ventas en Excel."""
        if not self.ventas_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        from utils.excel_utils import open_file_with_default_app
        open_file_with_default_app(self.ventas_manager.ventas_file)