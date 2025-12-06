"""
Tab de Deudas Pagadas - Histórico de deudas saldadas.
Muestra las deudas que fueron pagadas completamente o archivadas.
"""

from PyQt5 import QtWidgets, QtCore

from models.project_manager import ProjectManager
from models.cobranza_manager import CobranzaManager, DEUDAS_PAGADAS_HEADERS


class DeudasPagadasTab(QtWidgets.QWidget):
    """
    Tab para visualización de deudas pagadas (histórico).
    """
    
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
        
        # --- Top bar ---
        top_layout = QtWidgets.QHBoxLayout()
        
        self.cb_projects = QtWidgets.QComboBox()
        self.btn_refresh = QtWidgets.QPushButton("Refrescar")
        self.btn_open_file = QtWidgets.QPushButton("Abrir Excel")
        
        top_layout.addWidget(QtWidgets.QLabel("Proyecto:"))
        top_layout.addWidget(self.cb_projects)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_open_file)
        top_layout.addStretch()
        
        main_layout.addLayout(top_layout)
        
        # --- Info ---
        info = QtWidgets.QLabel(
            "Histórico de deudas pagadas o archivadas.\n"
            "• Las deudas se mueven aquí automáticamente cuando se saldan\n"
            "• Las deudas archivadas como incobrables también aparecen aquí"
        )
        info.setStyleSheet("font-style: italic; color: #555;")
        main_layout.addWidget(info)
        
        # --- Tabla ---
        self.table = QtWidgets.QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        main_layout.addWidget(self.table)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
    
    def _connect_signals(self):
        """Conecta las señales."""
        self.cb_projects.currentIndexChanged.connect(self.on_project_changed)
        self.btn_refresh.clicked.connect(self.refresh_table)
        self.btn_open_file.clicked.connect(self.open_deudas_pagadas_file)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos (solo archivos base, sin resúmenes)."""
        all_files = self.project_manager.list_projects("salidas")
        
        # Filtrar solo proyectos base
        projects = []
        for f in all_files:
            filename = f.upper()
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
        """Recarga la tabla de deudas pagadas."""
        if not self.cobranza_manager:
            return
        
        df = self.cobranza_manager.get_deudas_pagadas_df()
        
        if df.empty:
            self.table.setRowCount(0)
            self.table.setColumnCount(len(DEUDAS_PAGADAS_HEADERS))
            self.table.setHorizontalHeaderLabels(DEUDAS_PAGADAS_HEADERS)
            self.status.showMessage("No hay deudas pagadas registradas")
            return
        
        self.table.setRowCount(df.shape[0])
        self.table.setColumnCount(df.shape[1])
        
        header_labels = [str(col) for col in df.columns]
        self.table.setHorizontalHeaderLabels(header_labels)
        
        # Llenar tabla
        for r in range(df.shape[0]):
            for c in range(df.shape[1]):
                val = df.iat[r, c]
                item = QtWidgets.QTableWidgetItem(str(val))
                
                # Alinear números a la derecha
                if df.columns[c] in ("IMPORTE", "DEBE", "ABONO"):
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                
                self.table.setItem(r, c, item)
        
        self.table.resizeColumnsToContents()
        self.status.showMessage(f"{len(df)} deudas pagadas | Proyecto: {self.current_project}")
    
    def open_deudas_pagadas_file(self):
        """Abre el archivo de deudas pagadas en Excel."""
        if not self.cobranza_manager:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona un proyecto primero."
            )
            return
        
        from utils.excel_utils import open_file_with_default_app
        open_file_with_default_app(self.cobranza_manager.deudas_pagadas_file)