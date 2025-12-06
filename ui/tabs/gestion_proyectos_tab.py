"""
Tab de Gestión de Proyectos - Cierre de proyectos y arrastre de deudas.
Permite cerrar un proyecto y mover las deudas pendientes al siguiente.
"""

from PyQt5 import QtWidgets, QtCore, QtGui
import pandas as pd

from models.project_manager import ProjectManager
from models.cobranza_manager import CobranzaManager


class GestionProyectosTab(QtWidgets.QWidget):
    """
    Tab para gestión administrativa de proyectos.
    """
    
    # Señales
    proyecto_cerrado = QtCore.pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.project_manager = ProjectManager()
        
        self._setup_ui()
        self._connect_signals()
        self.refresh_projects()
    
    def _setup_ui(self):
        """Configura la interfaz del tab."""
        main_layout = QtWidgets.QVBoxLayout(self)
        
        # --- Banner ---
        banner = QtWidgets.QLabel("🔄 Cierre de Proyectos y Arrastre de Deudas")
        banner.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #007bff; "
            "padding: 15px; background: #e7f3ff; border-radius: 8px;"
        )
        main_layout.addWidget(banner)
        
        # --- Sección: Cierre de Proyecto ---
        cierre_group = QtWidgets.QGroupBox("📦 Cerrar Proyecto y Arrastrar Deudas")
        cierre_group.setStyleSheet("QGroupBox { font-weight: bold; padding-top: 10px; }")
        cierre_layout = QtWidgets.QVBoxLayout(cierre_group)
        
        # Info
        info_cierre = QtWidgets.QLabel(
            "El cierre de proyecto permite finalizar un mes/periodo y trasladar\n"
            "automáticamente las deudas pendientes al siguiente proyecto.\n\n"
            "¿Qué hace el cierre?\n"
            "✅ Traslada deudas pendientes al nuevo proyecto\n"
            "✅ Mantiene abonos y fechas de pago acumulados\n"
            "✅ Marca deudas como 'ARRASTRADAS' en el proyecto antiguo\n"
            "✅ El nuevo proyecto inicia con las deudas del mes anterior\n"
            "✅ Puedes agregar nuevas ventas con deuda al nuevo proyecto"
        )
        info_cierre.setStyleSheet("font-style: italic; color: #555; font-weight: 400;")
        cierre_layout.addWidget(info_cierre)
        
        # Formulario
        form_layout = QtWidgets.QFormLayout()
        
        self.cb_proyecto_actual = QtWidgets.QComboBox()
        self.cb_proyecto_actual.setMinimumWidth(200)
        form_layout.addRow("Proyecto a cerrar:", self.cb_proyecto_actual)
        
        self.txt_proyecto_nuevo = QtWidgets.QLineEdit()
        self.txt_proyecto_nuevo.setPlaceholderText("Ej: ABRIL_2025")
        self.txt_proyecto_nuevo.setMinimumWidth(200)
        form_layout.addRow("Nuevo proyecto:", self.txt_proyecto_nuevo)
        
        cierre_layout.addLayout(form_layout)
        
        # Botones
        btn_layout = QtWidgets.QHBoxLayout()
        
        self.btn_refresh = QtWidgets.QPushButton("🔄 Refrescar Lista")
        self.btn_preview = QtWidgets.QPushButton("👁️ Vista Previa")
        self.btn_preview.setStyleSheet("background: #17a2b8; color: white;")
        self.btn_cerrar = QtWidgets.QPushButton("✅ Cerrar Proyecto y Arrastrar Deudas")
        self.btn_cerrar.setStyleSheet("background: #28a745; color: white; font-weight: bold; padding: 10px;")
        
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_preview)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_cerrar)
        
        cierre_layout.addLayout(btn_layout)
        
        main_layout.addWidget(cierre_group)
        
        # --- Tabla de vista previa ---
        preview_group = QtWidgets.QGroupBox("📊 Vista Previa de Deudas a Arrastrar")
        preview_layout = QtWidgets.QVBoxLayout(preview_group)
        
        self.table = QtWidgets.QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        preview_layout.addWidget(self.table)
        
        main_layout.addWidget(preview_group)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
        
        # Proporciones
        main_layout.setStretch(2, 1)  # La tabla ocupa más espacio
    
    def _connect_signals(self):
        """Conecta las señales."""
        self.btn_refresh.clicked.connect(self.refresh_projects)
        self.btn_preview.clicked.connect(self.mostrar_vista_previa)
        self.btn_cerrar.clicked.connect(self.cerrar_proyecto_dialog)
        self.cb_proyecto_actual.currentIndexChanged.connect(self.on_proyecto_changed)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos."""
        all_files = self.project_manager.list_projects("salidas")
        
        # Filtrar solo proyectos base
        projects = []
        for f in all_files:
            filename = f.upper()
            if not any(filename.startswith(prefix) for prefix in ['VENTAS_', 'COBRANZA_', 'DEUDAS_PAGADAS_']):
                projects.append(f)
        
        self.cb_proyecto_actual.blockSignals(True)
        self.cb_proyecto_actual.clear()
        
        if not projects:
            self.cb_proyecto_actual.addItem("(ninguno)")
        else:
            for p in projects:
                project_name = p.replace(".xlsx", "") if p.endswith(".xlsx") else p
                self.cb_proyecto_actual.addItem(project_name)
        
        self.cb_proyecto_actual.blockSignals(False)
        
        if projects:
            self.on_proyecto_changed(0)
    
    def on_proyecto_changed(self, index):
        """Maneja el cambio de proyecto."""
        self.mostrar_vista_previa()
    
    def mostrar_vista_previa(self):
        """Muestra las deudas pendientes que se arrastrarían."""
        proyecto_actual = self.cb_proyecto_actual.currentText()
        
        if not proyecto_actual or proyecto_actual == "(ninguno)":
            self.table.setRowCount(0)
            self.status.showMessage("Selecciona un proyecto")
            return
        
        try:
            # Obtener deudas pendientes
            cobranza_mgr = CobranzaManager(proyecto_actual)
            
            # IMPORTANTE: Verificar si el archivo de cobranza existe
            import os
            if not os.path.exists(cobranza_mgr.cobranza_file):
                self.table.setRowCount(0)
                self.table.setColumnCount(0)
                self.status.showMessage(
                    f"⚠️ El proyecto '{proyecto_actual}' no tiene archivo de cobranza. "
                    f"Archivo esperado: COBRANZA_{proyecto_actual}.xlsx"
                )
                
                # Mostrar ayuda
                QtWidgets.QMessageBox.information(
                    self,
                    "Sin Archivo de Cobranza",
                    f"No se encontró el archivo:\n"
                    f"COBRANZA_{proyecto_actual}.xlsx\n\n"
                    f"Para crear el archivo de cobranza:\n"
                    f"1. Ve a la pestaña 'Ventas'\n"
                    f"2. Selecciona el proyecto '{proyecto_actual}'\n"
                    f"3. Verifica que haya ventas con DEBE\n"
                    f"4. Haz clic en 'Sincronizar con Cobranza'\n"
                    f"5. Vuelve aquí y presiona 'Refrescar Lista'"
                )
                return
            
            # Leer deudas pendientes
            deudas_pendientes = cobranza_mgr.get_deudas_pendientes_para_arrastre()
            
            # DEBUG: Mostrar información del archivo
            df_cobranza = cobranza_mgr.get_cobranza_df()
            print(f"DEBUG - Archivo: {cobranza_mgr.cobranza_file}")
            print(f"DEBUG - Total filas en cobranza: {len(df_cobranza)}")
            print(f"DEBUG - Deudas pendientes detectadas: {len(deudas_pendientes)}")
            if not df_cobranza.empty:
                print(f"DEBUG - Columnas: {df_cobranza.columns.tolist()}")
                print(f"DEBUG - Valores PAGADO únicos: {df_cobranza['PAGADO'].unique()}")
            
            if not deudas_pendientes:
                self.table.setRowCount(0)
                self.table.setColumnCount(0)
                self.status.showMessage(f"✅ No hay deudas pendientes en {proyecto_actual}")
                return
            
            # Convertir a DataFrame para visualización
            df = pd.DataFrame(deudas_pendientes)
            
            # Seleccionar columnas relevantes
            cols_mostrar = ["CLIENTE", "ORIGEN", "DEBE", "ABONO", "DEUDA RESTANTE", "FECHA PAGO"]
            df_display = df[cols_mostrar]
            
            # Configurar tabla
            self.table.setRowCount(df_display.shape[0])
            self.table.setColumnCount(df_display.shape[1])
            self.table.setHorizontalHeaderLabels(cols_mostrar)
            
            # Calcular totales
            total_debe = 0
            total_abono = 0
            total_restante = 0
            
            # Llenar tabla
            for r in range(df_display.shape[0]):
                for c in range(df_display.shape[1]):
                    val = df_display.iat[r, c]
                    item = QtWidgets.QTableWidgetItem(str(val) if pd.notna(val) else "")
                    
                    # Alinear números
                    if df_display.columns[c] in ("DEBE", "ABONO", "DEUDA RESTANTE"):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                        
                        # Acumular totales
                        num_val = pd.to_numeric(val, errors='coerce')
                        if pd.notna(num_val):
                            if df_display.columns[c] == "DEBE":
                                total_debe += num_val
                            elif df_display.columns[c] == "ABONO":
                                total_abono += num_val
                            elif df_display.columns[c] == "DEUDA RESTANTE":
                                total_restante += num_val
                    
                    # Colorear DEUDA RESTANTE
                    if df_display.columns[c] == "DEUDA RESTANTE":
                        item.setBackground(QtGui.QColor(255, 200, 200))
                    
                    # Colorear ORIGEN (proyectos anteriores en amarillo)
                    if df_display.columns[c] == "ORIGEN":
                        if str(val) != proyecto_actual:
                            item.setBackground(QtGui.QColor(255, 255, 200))
                    
                    self.table.setItem(r, c, item)
            
            self.table.resizeColumnsToContents()
            
            # Status
            self.status.showMessage(
                f"⚠️ {len(deudas_pendientes)} deudas pendientes | "
                f"Total Debe: S/ {total_debe:,.2f} | "
                f"Total Abonado: S/ {total_abono:,.2f} | "
                f"Total Restante: S/ {total_restante:,.2f}"
            )
            
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"Error al cargar vista previa:\n{e}"
            )
    
    def cerrar_proyecto_dialog(self):
        """Muestra diálogo de confirmación y cierra el proyecto."""
        proyecto_actual = self.cb_proyecto_actual.currentText()
        proyecto_nuevo = self.txt_proyecto_nuevo.text().strip()
        
        # Validaciones
        if not proyecto_actual or proyecto_actual == "(ninguno)":
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Selecciona el proyecto a cerrar."
            )
            return
        
        if not proyecto_nuevo:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "Ingresa el nombre del nuevo proyecto."
            )
            return
        
        if proyecto_nuevo == proyecto_actual:
            QtWidgets.QMessageBox.warning(
                self,
                "Atención",
                "El nuevo proyecto debe tener un nombre diferente."
            )
            return
        
        try:
            # Obtener deudas pendientes
            cobranza_mgr = CobranzaManager(proyecto_actual)
            deudas_pendientes = cobranza_mgr.get_deudas_pendientes_para_arrastre()
            
            if not deudas_pendientes:
                res = QtWidgets.QMessageBox.question(
                    self,
                    "Sin Deudas Pendientes",
                    f"El proyecto '{proyecto_actual}' no tiene deudas pendientes.\n\n"
                    f"¿Deseas crear el nuevo proyecto '{proyecto_nuevo}' de todas formas?",
                    QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
                )
                
                if res == QtWidgets.QMessageBox.Yes:
                    # Crear proyecto vacío
                    self.project_manager.create_project("salidas", proyecto_nuevo)
                    self.project_manager.create_project("entradas", proyecto_nuevo)
                    
                    QtWidgets.QMessageBox.information(
                        self,
                        "Proyecto Creado",
                        f"Nuevo proyecto '{proyecto_nuevo}' creado exitosamente.\n\n"
                        f"No se arrastró ninguna deuda (no había deudas pendientes)."
                    )
                    
                    self.refresh_projects()
                    self.proyecto_cerrado.emit()
                
                return
            
            # Calcular totales para mostrar
            total_debe = sum(d.get('DEBE', 0) for d in deudas_pendientes)
            total_abono = sum(d.get('ABONO', 0) for d in deudas_pendientes)
            total_restante = sum(d.get('DEUDA RESTANTE', 0) for d in deudas_pendientes)
            
            # Confirmar cierre
            res = QtWidgets.QMessageBox.question(
                self,
                "Confirmar Cierre de Proyecto",
                f"¿Cerrar el proyecto '{proyecto_actual}' y arrastrar deudas?\n\n"
                f"📊 RESUMEN DEL CIERRE:\n"
                f"• Proyecto a cerrar: {proyecto_actual}\n"
                f"• Nuevo proyecto: {proyecto_nuevo}\n"
                f"• Deudas a arrastrar: {len(deudas_pendientes)}\n"
                f"• Total debe: S/ {total_debe:,.2f}\n"
                f"• Total abonado: S/ {total_abono:,.2f}\n"
                f"• Total restante: S/ {total_restante:,.2f}\n\n"
                f"🔄 QUÉ SUCEDERÁ:\n"
                f"1. Se crearán los archivos del nuevo proyecto\n"
                f"2. Las {len(deudas_pendientes)} deudas se copiarán al nuevo proyecto\n"
                f"3. Se mantendrán los abonos y fechas de pago\n"
                f"4. Las deudas en el proyecto antiguo se marcarán como 'ARRASTRADAS'\n"
                f"5. Podrás seguir trabajando en el nuevo proyecto\n\n"
                f"✅ Esta operación NO elimina datos, solo los organiza.\n\n"
                f"¿Continuar con el cierre?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
            )
            
            if res != QtWidgets.QMessageBox.Yes:
                return
            
            # Crear progreso
            progress = QtWidgets.QProgressDialog(
                "Cerrando proyecto y arrastrando deudas...",
                None,
                0,
                0,
                self
            )
            progress.setWindowTitle("Procesando")
            progress.setWindowModality(QtCore.Qt.WindowModal)
            progress.show()
            QtWidgets.QApplication.processEvents()
            
            # Ejecutar cierre
            success, mensaje, num_arrastradas = cobranza_mgr.cerrar_proyecto_y_arrastrar(
                proyecto_nuevo
            )
            
            progress.close()
            
            if success:
                QtWidgets.QMessageBox.information(
                    self,
                    "✅ Cierre Exitoso",
                    mensaje
                )
                
                # Limpiar y actualizar
                self.txt_proyecto_nuevo.clear()
                self.refresh_projects()
                self.proyecto_cerrado.emit()
            else:
                QtWidgets.QMessageBox.critical(
                    self,
                    "Error",
                    f"No se pudo cerrar el proyecto:\n\n{mensaje}"
                )
        
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Error",
                f"Error al cerrar proyecto:\n{e}"
            )