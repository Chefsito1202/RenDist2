"""
Tab de Cobranza - Gestión de deudas, abonos y seguimiento de pagos.
Permite registrar abonos, archivar deudas incobrables y ver deudas pagadas.
"""

from PyQt5 import QtWidgets, QtCore, QtGui
from datetime import datetime
import pandas as pd

from models.project_manager import ProjectManager
from models.cobranza_manager import CobranzaManager, COBRANZA_HEADERS


class CobranzaTab(QtWidgets.QWidget):
    """
    Tab para gestión de cobranza.
    """
    
    # Señal para notificar cambios
    cobranza_updated = QtCore.pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.project_manager = ProjectManager()
        self.cobranza_manager = None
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
        self.btn_refresh = QtWidgets.QPushButton("🔄 Refrescar")
        self.btn_registrar_abono = QtWidgets.QPushButton("💰 Registrar Abono")
        self.btn_registrar_abono.setStyleSheet("background: #28a745; color: white; font-weight: bold;")
        self.btn_archivar = QtWidgets.QPushButton("📦 Archivar Incobrable")
        self.btn_open_file = QtWidgets.QPushButton("Abrir Excel")
        
        top_layout.addWidget(QtWidgets.QLabel("Proyecto:"))
        top_layout.addWidget(self.cb_projects)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_registrar_abono)
        top_layout.addWidget(self.btn_archivar)
        top_layout.addWidget(self.btn_open_file)
        top_layout.addStretch()
        
        main_layout.addLayout(top_layout)
        
        # --- Info ---
        info = QtWidgets.QLabel(
            "Sistema de Cobranza - Gestión de deudas pendientes.\n"
            "• Selecciona una fila y haz clic en 'Registrar Abono' para registrar un pago\n"
            "• Las deudas saldadas se mueven automáticamente a 'Deudas Pagadas'\n"
            "• Usa 'Archivar Incobrable' para deudas que no se cobrarán"
        )
        info.setStyleSheet("font-style: italic; color: #555; font-weight: 400;")
        main_layout.addWidget(info)
        
        # --- Tabla de cobranza ---
        self.table = QtWidgets.QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        main_layout.addWidget(self.table)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.cb_projects.currentIndexChanged.connect(self.on_project_changed)
        self.btn_refresh.clicked.connect(self.refresh_table)
        self.btn_registrar_abono.clicked.connect(self.registrar_abono_dialog)
        self.btn_archivar.clicked.connect(self.archivar_incobrable)
        self.btn_open_file.clicked.connect(self.open_cobranza_file)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos."""
        projects = self.project_manager.list_projects("salidas")
        
        self.cb_projects.blockSignals(True)
        self.cb_projects.clear()
        
        if not projects:
            self.cb_projects.addItem("(ninguno)")
        else:
            for p in projects:
                project_name = p.replace(".xlsx", "")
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
            self.cobranza_manager = None
            self.table.setRowCount(0)
            return
        
        self.current_project = project
        self.cobranza_manager = CobranzaManager(project)
        self.refresh_table()
    
    def refresh_table(self):
        """Recarga la tabla de cobranza."""
        if not self.cobranza_manager:
            return
        
        df = self.cobranza_manager.get_cobranza_df()
        
        if df.empty:
            self.table.setRowCount(0)
            self.table.setColumnCount(len(COBRANZA_HEADERS))
            self.table.setHorizontalHeaderLabels(COBRANZA_HEADERS)
            self.status.showMessage("No hay deudas pendientes ✓")
            return
        
        self.table.setRowCount(df.shape[0])
        self.table.setColumnCount(df.shape[1])
        
        header_labels = [str(col) for col in df.columns]
        self.table.setHorizontalHeaderLabels(header_labels)
        
        # Calcular totales
        total_debe = 0
        total_abono = 0
        total_restante = 0
        
        # Llenar tabla
        for r in range(df.shape[0]):
            for c in range(df.shape[1]):
                val = df.iat[r, c]
                item = QtWidgets.QTableWidgetItem(str(val) if pd.notna(val) else "")
                
                # Alinear números a la derecha
                if df.columns[c] in ("IMPORTE", "DEBE", "ABONO", "DEUDA RESTANTE"):
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    
                    # Acumular totales
                    num_val = pd.to_numeric(val, errors='coerce')
                    if pd.notna(num_val):
                        if df.columns[c] == "DEBE":
                            total_debe += num_val
                        elif df.columns[c] == "ABONO":
                            total_abono += num_val
                        elif df.columns[c] == "DEUDA RESTANTE":
                            total_restante += num_val
                
                # Colorear DEUDA RESTANTE
                if df.columns[c] == "DEUDA RESTANTE":
                    deuda_val = pd.to_numeric(val, errors='coerce')
                    if pd.notna(deuda_val):
                        if deuda_val > 0:
                            # Rojo claro para deudas pendientes
                            item.setBackground(QtGui.QColor(255, 200, 200))
                        else:
                            # Verde para saldadas
                            item.setBackground(QtGui.QColor(200, 255, 200))
                
                # Colorear ORIGEN
                if df.columns[c] == "ORIGEN":
                    origen = str(val)
                    if origen != self.current_project:
                        # Amarillo para deudas arrastradas de proyectos anteriores
                        item.setBackground(QtGui.QColor(255, 255, 200))
                
                self.table.setItem(r, c, item)
        
        self.table.resizeColumnsToContents()
        
        # Mostrar totales en status
        self.status.showMessage(
            f"{len(df)} deudas pendientes | "
            f"Total Debe: S/ {total_debe:,.2f} | "
            f"Total Abonado: S/ {total_abono:,.2f} | "
            f"Total Restante: S/ {total_restante:,.2f}"
        )
    
    def registrar_abono_dialog(self):
        """Muestra diálogo para registrar un abono."""
        if not self.cobranza_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        # Obtener fila seleccionada
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona una deuda de la tabla para registrar un abono."
            )
            return
        
        row_index = selected_rows[0].row()
        
        # Obtener datos de la deuda
        df = self.cobranza_manager.get_cobranza_df()
        
        if row_index >= len(df):
            return
        
        deuda = df.iloc[row_index]
        cliente = deuda["CLIENTE"]
        debe = pd.to_numeric(deuda["DEBE"], errors='coerce') or 0
        abono_anterior = pd.to_numeric(deuda["ABONO"], errors='coerce') or 0
        deuda_restante = pd.to_numeric(deuda["DEUDA RESTANTE"], errors='coerce') or 0
        
        # Crear diálogo
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("Registrar Abono")
        dialog.resize(400, 250)
        
        layout = QtWidgets.QVBoxLayout(dialog)
        
        # Información de la deuda
        info_group = QtWidgets.QGroupBox("Información de la Deuda")
        info_layout = QtWidgets.QFormLayout(info_group)
        
        info_layout.addRow("Cliente:", QtWidgets.QLabel(cliente))
        info_layout.addRow("Deuda Original:", QtWidgets.QLabel(f"S/ {debe:,.2f}"))
        info_layout.addRow("Abonado:", QtWidgets.QLabel(f"S/ {abono_anterior:,.2f}"))
        info_layout.addRow("Deuda Restante:", QtWidgets.QLabel(
            f"<b>S/ {deuda_restante:,.2f}</b>"
        ))
        
        layout.addWidget(info_group)
        
        # Inputs
        input_group = QtWidgets.QGroupBox("Registrar Abono")
        input_layout = QtWidgets.QFormLayout(input_group)
        
        abono_input = QtWidgets.QDoubleSpinBox()
        abono_input.setRange(0, deuda_restante)
        abono_input.setDecimals(2)
        abono_input.setValue(deuda_restante)  # Por defecto: pago completo
        abono_input.setPrefix("S/ ")
        
        fecha_input = QtWidgets.QLineEdit()
        fecha_input.setText(datetime.now().strftime("%d/%m/%Y"))
        
        input_layout.addRow("Monto del Abono:", abono_input)
        input_layout.addRow("Fecha de Pago:", fecha_input)
        
        layout.addWidget(input_group)
        
        # Botones
        button_layout = QtWidgets.QHBoxLayout()
        btn_ok = QtWidgets.QPushButton("Registrar")
        btn_cancel = QtWidgets.QPushButton("Cancelar")
        
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel.clicked.connect(dialog.reject)
        
        button_layout.addWidget(btn_ok)
        button_layout.addWidget(btn_cancel)
        
        layout.addLayout(button_layout)
        
        # Ejecutar diálogo
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            abono = abono_input.value()
            fecha = fecha_input.text()
            
            if abono <= 0:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Error",
                    "El monto del abono debe ser mayor a 0."
                )
                return
            
            # Registrar abono
            success, message = self.cobranza_manager.registrar_abono(
                row_index, 
                abono, 
                fecha
            )
            
            if success:
                QtWidgets.QMessageBox.information(
                    self,
                    "Abono Registrado",
                    message
                )
                self.refresh_table()
                self.cobranza_updated.emit()
            else:
                QtWidgets.QMessageBox.critical(
                    self,
                    "Error",
                    message
                )
    
    def archivar_incobrable(self):
        """Archiva una deuda como incobrable."""
        if not self.cobranza_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        # Obtener fila seleccionada
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona una deuda de la tabla para archivar."
            )
            return
        
        row_index = selected_rows[0].row()
        
        # Obtener datos de la deuda
        df = self.cobranza_manager.get_cobranza_df()
        
        if row_index >= len(df):
            return
        
        deuda = df.iloc[row_index]
        cliente = deuda["CLIENTE"]
        deuda_restante = pd.to_numeric(deuda["DEUDA RESTANTE"], errors='coerce') or 0
        
        # Confirmar
        res = QtWidgets.QMessageBox.question(
            self,
            "Confirmar Archivo",
            f"¿Archivar esta deuda como incobrable?\n\n"
            f"Cliente: {cliente}\n"
            f"Deuda Restante: S/ {deuda_restante:,.2f}\n\n"
            f"Esta deuda se moverá a 'Deudas Pagadas' con estado ARCHIVADO.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        # Archivar
        success, message = self.cobranza_manager.archivar_deuda_incobrable(row_index)
        
        if success:
            QtWidgets.QMessageBox.information(
                self,
                "Deuda Archivada",
                message
            )
            self.refresh_table()
            self.cobranza_updated.emit()
        else:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                message
            )
    
    def open_cobranza_file(self):
        """Abre el archivo de cobranza en Excel."""
        if not self.cobranza_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        from utils.excel_utils import open_file_with_default_app
        open_file_with_default_app(self.cobranza_manager.cobranza_file)