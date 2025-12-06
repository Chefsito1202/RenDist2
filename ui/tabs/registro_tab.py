"""
Tab de Registro - Para insertar y guardar salidas o entradas.
Incluye previsualización de productos con mapeo de alias y unidades.
ACTUALIZADO: Genera automáticamente ventas/compras al guardar.
"""

import os
import traceback
from PyQt5 import QtWidgets, QtCore

from config.settings import HEADERS_SALIDAS, HEADERS_ENTRADAS, MSG_ROWS_SAVED
from models.project_manager import ProjectManager
from models.stock_manager import StockManager

# IMPORTS CRÍTICOS - Verificar que estén presentes
try:
    from models.ventas_manager import VentasManager
    print("✓ VentasManager importado correctamente")
except ImportError as e:
    print(f"❌ ERROR importando VentasManager: {e}")
    VentasManager = None

try:
    from models.compras_manager import ComprasManager
    print("✓ ComprasManager importado correctamente")
except ImportError as e:
    print(f"❌ ERROR importando ComprasManager: {e}")
    ComprasManager = None

from ui.dialogs.new_message_dialog import NewMessageDialog


class RegistroTab(QtWidgets.QWidget):
    """
    Tab para registro de movimientos (salidas o entradas).
    """
    
    # Señales
    stock_updated = QtCore.pyqtSignal()
    ventas_updated = QtCore.pyqtSignal()  # NUEVO
    compras_updated = QtCore.pyqtSignal()  # NUEVO
    
    def __init__(self, mode="salidas", stock_manager=None):
        super().__init__()
        self.mode = mode
        self.headers = HEADERS_SALIDAS if mode == "salidas" else HEADERS_ENTRADAS
        self.parsed_rows = []
        self.stock_manager = stock_manager
        self.project_manager = ProjectManager()
        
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
        self.btn_newproj = QtWidgets.QPushButton("Nuevo proyecto")
        self.btn_openproj = QtWidgets.QPushButton("Abrir proyecto")
        
        top_layout.addWidget(QtWidgets.QLabel("Proyecto:"))
        top_layout.addWidget(self.cb_projects)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_newproj)
        top_layout.addWidget(self.btn_openproj)
        
        main_layout.addLayout(top_layout)
        
        # --- Middle bar: Acciones ---
        mid_layout = QtWidgets.QHBoxLayout()
        
        self.btn_insert = QtWidgets.QPushButton("Insertar mensaje nuevo")
        self.btn_save = QtWidgets.QPushButton("Guardar filas (en Excel y Stock)")
        self.btn_save.setEnabled(False)
        self.btn_openfolder = QtWidgets.QPushButton("Abrir carpeta de proyectos")
        
        mid_layout.addWidget(self.btn_insert)
        mid_layout.addWidget(self.btn_save)
        mid_layout.addWidget(self.btn_openfolder)
        
        main_layout.addLayout(mid_layout)
        
        # --- Tabla de previsualización ---
        self.table = QtWidgets.QTableWidget(0, len(self.headers) + 1)
        self.table.setHorizontalHeaderLabels(self.headers + ["Eliminar"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(
            len(self.headers), 
            QtWidgets.QHeaderView.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        
        main_layout.addWidget(self.table)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.btn_refresh.clicked.connect(self.refresh_projects)
        self.btn_newproj.clicked.connect(self.create_project_dialog)
        self.btn_openproj.clicked.connect(self.open_project)
        self.btn_insert.clicked.connect(self.insert_message_dialog)
        self.btn_save.clicked.connect(self.save_rows_to_project)
        self.btn_openfolder.clicked.connect(self.open_projects_folder)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos en el combobox."""
        projects = self.project_manager.list_projects(self.mode)
        
        self.cb_projects.clear()
        
        if not projects:
            self.cb_projects.addItem("(ninguno)")
        else:
            for p in projects:
                self.cb_projects.addItem(p)
        
        self.status.showMessage(f"{len(projects)} proyectos ({self.mode})")
    
    def create_project_dialog(self):
        """Muestra diálogo para crear un nuevo proyecto."""
        text, ok = QtWidgets.QInputDialog.getText(
            self, 
            "Crear proyecto", 
            "Nombre del proyecto (p.ej. MARZO_2025):"
        )
        
        if not ok or not text.strip():
            return
        
        created, path = self.project_manager.create_project(self.mode, text.strip())
        
        if created:
            QtWidgets.QMessageBox.information(
                self, 
                "Creado", 
                f"Proyecto creado:\n{path.split('/')[-1]}"
            )
        else:
            QtWidgets.QMessageBox.warning(
                self, 
                "Existe", 
                f"El archivo ya existe:\n{path.split('/')[-1]}"
            )
        
        self.refresh_projects()
    
    def open_project(self):
        """Abre el proyecto seleccionado con la aplicación predeterminada."""
        proj = self.cb_projects.currentText()
        
        if not proj or proj == "(ninguno)":
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "Selecciona un proyecto."
            )
            return
        
        self.project_manager.open_project(self.mode, proj)
    
    def open_projects_folder(self):
        """Abre la carpeta de proyectos en el explorador."""
        self.project_manager.open_projects_folder(self.mode)
    
    def insert_message_dialog(self):
        """Muestra diálogo para insertar un nuevo mensaje."""
        dlg = NewMessageDialog(mode=self.mode, parent=self)
        
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            rows = dlg.parsed_rows
            self.parsed_rows.extend(rows)
            self.populate_table(self.parsed_rows)
            self.btn_save.setEnabled(len(self.parsed_rows) > 0)
            self.status.showMessage(f"{len(self.parsed_rows)} filas listas para guardar.")
    
    def populate_table(self, rows):
        """
        Puebla la tabla con las filas parseadas.
        Mapea alias a nombres maestros y unidades a unidades registradas.
        """
        self.table.setRowCount(0)
        self.stock_manager.refresh()
        
        for r in rows:
            idx = self.table.rowCount()
            self.table.insertRow(idx)
            
            # Obtener información del producto
            alias = (r.get('PRODUCTO') or "").strip()
            unit = (r.get('UNIDAD') or "").strip().upper()
            quantity = r.get('CANTIDAD') or 0
            forma_pago = r.get('FORMA DE PAGO') or ""
            
            # Mapeo de alias y unidad
            product_id, master_name = self.stock_manager.get_product_master_info(alias)
            _, mapped_unit_name = self.stock_manager.get_base_quantity(
                product_id, unit, quantity
            ) if product_id else (None, None)
            
            # Validar forma de pago
            if forma_pago:
                forma_pago = self.stock_manager.validate_forma_pago(forma_pago)
            
            display_name = master_name if master_name else alias
            display_unit = mapped_unit_name if mapped_unit_name else unit
            
            # Preparar fila con datos mapeados
            temp_row = r.copy()
            temp_row['PRODUCTO'] = display_name
            temp_row['UNIDAD'] = display_unit
            temp_row['FORMA DE PAGO'] = forma_pago
            
            # Llenar celdas
            for c, key in enumerate(self.headers):
                val = temp_row.get(key, "")
                item = QtWidgets.QTableWidgetItem(str(val))
                
                # Hacer PRODUCTO y UNIDAD de solo lectura
                if key in ("PRODUCTO", "UNIDAD"):
                    item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
                
                # Alinear números a la derecha
                if key in ("CANTIDAD", "PRECIO UNITARIO", "PRECIO TOTAL"):
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                
                self.table.setItem(idx, c, item)
            
            # Botón eliminar
            btn = QtWidgets.QPushButton("Eliminar")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(lambda ch, b=btn: self.on_delete_button_clicked(b))
            self.table.setCellWidget(idx, len(self.headers), btn)
        
        self.table.resizeColumnsToContents()
    
    def on_delete_button_clicked(self, btn):
        """Maneja el clic en el botón eliminar de una fila."""
        col = len(self.headers)
        row_to_del = None
        
        # Encontrar la fila del botón
        for r in range(self.table.rowCount()):
            w = self.table.cellWidget(r, col)
            if w is btn:
                row_to_del = r
                break
        
        if row_to_del is None:
            return
        
        # Confirmar eliminación
        res = QtWidgets.QMessageBox.question(
            self, 
            "Confirmar eliminación", 
            "¿Eliminar esta fila?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        # Eliminar fila
        if 0 <= row_to_del < len(self.parsed_rows):
            del self.parsed_rows[row_to_del]
        
        self.table.removeRow(row_to_del)
        self.status.showMessage(f"Fila eliminada. Quedan {len(self.parsed_rows)} filas.")
        self.btn_save.setEnabled(len(self.parsed_rows) > 0)
    
    def save_rows_to_project(self):
        """
        Guarda las filas en el proyecto seleccionado y actualiza el stock.
        ACTUALIZADO: También genera ventas/compras automáticamente.
        """
        proj = self.cb_projects.currentText()
        
        if not proj or proj == "(ninguno)":
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "Selecciona un proyecto antes de guardar."
            )
            return
        
        if not self.parsed_rows:
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "No hay filas para guardar."
            )
            return
        
        if not self.stock_manager:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error", 
                "StockManager no está inicializado."
            )
            return
        
        # Validar y mapear
        errored_rows = []
        updates_to_make = []
        mapped_rows_for_save = []
        
        self.stock_manager.refresh()
        
        for i, row in enumerate(self.parsed_rows):
            alias = (row.get('PRODUCTO') or "").strip()
            unit = (row.get('UNIDAD') or "").strip().upper()
            quantity = row.get('CANTIDAD') or 0
            
            if not alias:
                errored_rows.append(f"Fila {i+1}: No tiene nombre de producto.")
                continue
            
            if not unit:
                errored_rows.append(f"Fila {i+1} ({alias}): No tiene UNIDAD.")
                continue
            
            if quantity == 0:
                continue
            
            # Mapear alias a ID y nombre maestro
            product_id, master_name = self.stock_manager.get_product_master_info(alias)
            
            if product_id is None:
                errored_rows.append(
                    f"Fila {i+1}: Alias '{row.get('PRODUCTO')}' no reconocido.\n"
                    f"Revisa 'PRODUCTOS_ALIASES.xlsx'."
                )
                continue
            
            # Mapear unidad a cantidad base
            base_quantity, mapped_unit_name = self.stock_manager.get_base_quantity(
                product_id, unit, quantity
            )
            
            if base_quantity is None:
                errored_rows.append(
                    f"Fila {i+1} ({alias}): Unidad '{unit}' no reconocida.\n"
                    f"Revisa 'PRODUCTOS_UNIDADES.xlsx'."
                )
                continue
            
            # Agregar a las actualizaciones
            updates_to_make.append({
                'id': product_id, 
                'qty': base_quantity, 
                'row_idx': i
            })
            
            # Preparar fila para guardar
            mapped_row = row.copy()
            mapped_row['PRODUCTO'] = master_name
            mapped_row['UNIDAD'] = mapped_unit_name
            
            # Validar forma de pago
            if mapped_row.get('FORMA DE PAGO'):
                mapped_row['FORMA DE PAGO'] = self.stock_manager.validate_forma_pago(
                    mapped_row['FORMA DE PAGO']
                )
            
            mapped_rows_for_save.append(mapped_row)
        
        # Si hay errores, mostrarlos y abortar
        if errored_rows:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error de Validación",
                "No se puede guardar. Errores encontrados:\n\n" + 
                "\n".join(errored_rows) + 
                "\n\nCorrige los mensajes o los archivos de configuración."
            )
            return
        
        # Guardar
        try:
            # 1. Guardar en Excel de movimientos detallados
            self.project_manager.append_rows(self.mode, proj, mapped_rows_for_save)
            
            # 2. Actualizar stock
            self.stock_manager.apply_batch_updates(updates_to_make, self.mode)
            
            # 3. NUEVO: Generar ventas/compras automáticamente
            print("\n" + "=" * 60)
            print("INICIANDO GENERACIÓN DE RESÚMENES")
            print("=" * 60)
            
            # Verificar que los managers estén disponibles
            if self.mode == "salidas" and VentasManager is None:
                print("❌ ERROR CRÍTICO: VentasManager no se pudo importar")
                print("   Verifica que el archivo models/ventas_manager.py existe")
                QtWidgets.QMessageBox.warning(
                    self,
                    "Advertencia",
                    "No se pudo generar el resumen de ventas.\n"
                    "Falta el archivo models/ventas_manager.py"
                )
                return
            
            if self.mode == "entradas" and ComprasManager is None:
                print("❌ ERROR CRÍTICO: ComprasManager no se pudo importar")
                return
            
            # Limpiar nombre del proyecto (quitar .xlsx si existe)
            project_name = proj
            if project_name.lower().endswith(".xlsx"):
                project_name = project_name[:-5]  # Quitar últimos 5 caracteres (.xlsx)
            
            print(f"📋 Proyecto: '{project_name}'")
            print(f"📄 Archivo: '{proj}'")
            print(f"🔧 Modo: {self.mode}")
            
            if self.mode == "salidas":
                # Generar ventas
                try:
                    print("\n📊 GENERACIÓN DE VENTAS:")
                    print("-" * 60)
                    
                    ventas_mgr = VentasManager(project_name)
                    print(f"✓ VentasManager inicializado")
                    print(f"✓ Archivo destino: {ventas_mgr.ventas_file}")
                    
                    salidas_path = self.project_manager.get_project_path(self.mode, proj)
                    print(f"✓ Archivo origen: {salidas_path}")
                    print(f"✓ Existe: {os.path.exists(salidas_path)}")
                    
                    if not os.path.exists(salidas_path):
                        print("❌ ERROR: El archivo de salidas no existe")
                        return
                    
                    ventas = ventas_mgr.generate_ventas_from_salidas(salidas_path)
                    print(f"✓ Ventas procesadas: {len(ventas) if ventas else 0}")
                    
                    if ventas:
                        for i, v in enumerate(ventas, 1):
                            print(f"   Venta {i}: Cliente={v.get('CLIENTE','N/A')}, "
                                  f"Importe={v.get('IMPORTE',0):.2f}")
                        
                        print("\n💾 Guardando ventas...")
                        success = ventas_mgr.append_ventas(ventas)
                        
                        if success:
                            print(f"✅ ÉXITO: {len(ventas)} ventas guardadas")
                            print(f"   Archivo: VENTAS_{project_name}.xlsx")
                            self.ventas_updated.emit()
                        else:
                            print("❌ ERROR al guardar ventas")
                    else:
                        print("⚠️  No se generaron ventas (datos insuficientes)")
                        
                except Exception as e:
                    print(f"\n❌ EXCEPCIÓN al generar ventas:")
                    print(f"   {type(e).__name__}: {e}")
                    traceback.print_exc()
                    
            else:
                # Generar compras
                try:
                    print("\n📊 GENERACIÓN DE COMPRAS:")
                    print("-" * 60)
                    
                    compras_mgr = ComprasManager(project_name)
                    entradas_path = self.project_manager.get_project_path(self.mode, proj)
                    
                    print(f"✓ Archivo origen: {entradas_path}")
                    
                    compras = compras_mgr.generate_compras_from_entradas(entradas_path)
                    print(f"✓ Compras procesadas: {len(compras) if compras else 0}")
                    
                    if compras:
                        success = compras_mgr.append_compras(compras)
                        if success:
                            print(f"✅ {len(compras)} compras guardadas")
                            self.compras_updated.emit()
                    else:
                        print("⚠️  No se generaron compras")
                        
                except Exception as e:
                    print(f"\n❌ EXCEPCIÓN al generar compras:")
                    print(f"   {type(e).__name__}: {e}")
                    traceback.print_exc()
            
            print("=" * 60 + "\n")
            
            # 4. Éxito
            success_msg = MSG_ROWS_SAVED.format(len(mapped_rows_for_save), proj)
            if self.mode == "salidas":
                success_msg += f"\n\nSe generaron automáticamente los resúmenes en 'VENTAS_{project_name}.xlsx'"
            else:
                success_msg += f"\n\nSe generaron automáticamente los resúmenes en 'COMPRAS_{project_name}.xlsx'"
            
            QtWidgets.QMessageBox.information(
                self, 
                "Guardado Completo",
                success_msg
            )
            
            # 5. Limpiar tabla
            self.parsed_rows = []
            self.table.setRowCount(0)
            self.btn_save.setEnabled(False)
            self.status.showMessage("Guardado, Stock actualizado y Ventas/Compras generadas.")
            
            # 6. Emitir señal
            self.stock_updated.emit()
            
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error", 
                f"Ocurrió un error al guardar:\n{e}"
            )
            traceback.print_exc()
    
    def __init__(self, mode="salidas", stock_manager=None):
        super().__init__()
        self.mode = mode
        self.headers = HEADERS_SALIDAS if mode == "salidas" else HEADERS_ENTRADAS
        self.parsed_rows = []
        self.stock_manager = stock_manager
        self.project_manager = ProjectManager()
        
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
        self.btn_newproj = QtWidgets.QPushButton("Nuevo proyecto")
        self.btn_openproj = QtWidgets.QPushButton("Abrir proyecto")
        
        top_layout.addWidget(QtWidgets.QLabel("Proyecto:"))
        top_layout.addWidget(self.cb_projects)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addWidget(self.btn_newproj)
        top_layout.addWidget(self.btn_openproj)
        
        main_layout.addLayout(top_layout)
        
        # --- Middle bar: Acciones ---
        mid_layout = QtWidgets.QHBoxLayout()
        
        self.btn_insert = QtWidgets.QPushButton("Insertar mensaje nuevo")
        self.btn_save = QtWidgets.QPushButton("Guardar filas (en Excel y Stock)")
        self.btn_save.setEnabled(False)
        self.btn_openfolder = QtWidgets.QPushButton("Abrir carpeta de proyectos")
        
        mid_layout.addWidget(self.btn_insert)
        mid_layout.addWidget(self.btn_save)
        mid_layout.addWidget(self.btn_openfolder)
        
        main_layout.addLayout(mid_layout)
        
        # --- Tabla de previsualización ---
        self.table = QtWidgets.QTableWidget(0, len(self.headers) + 1)
        self.table.setHorizontalHeaderLabels(self.headers + ["Eliminar"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(
            len(self.headers), 
            QtWidgets.QHeaderView.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        
        main_layout.addWidget(self.table)
        
        # --- Status bar ---
        self.status = QtWidgets.QStatusBar()
        main_layout.addWidget(self.status)
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.btn_refresh.clicked.connect(self.refresh_projects)
        self.btn_newproj.clicked.connect(self.create_project_dialog)
        self.btn_openproj.clicked.connect(self.open_project)
        self.btn_insert.clicked.connect(self.insert_message_dialog)
        self.btn_save.clicked.connect(self.save_rows_to_project)
        self.btn_openfolder.clicked.connect(self.open_projects_folder)
    
    def refresh_projects(self):
        """Recarga la lista de proyectos en el combobox."""
        projects = self.project_manager.list_projects(self.mode)
        
        self.cb_projects.clear()
        
        if not projects:
            self.cb_projects.addItem("(ninguno)")
        else:
            for p in projects:
                self.cb_projects.addItem(p)
        
        self.status.showMessage(f"{len(projects)} proyectos ({self.mode})")
    
    def create_project_dialog(self):
        """Muestra diálogo para crear un nuevo proyecto."""
        text, ok = QtWidgets.QInputDialog.getText(
            self, 
            "Crear proyecto", 
            "Nombre del proyecto (p.ej. MARZO_2025):"
        )
        
        if not ok or not text.strip():
            return
        
        created, path = self.project_manager.create_project(self.mode, text.strip())
        
        if created:
            QtWidgets.QMessageBox.information(
                self, 
                "Creado", 
                f"Proyecto creado:\n{path.split('/')[-1]}"
            )
        else:
            QtWidgets.QMessageBox.warning(
                self, 
                "Existe", 
                f"El archivo ya existe:\n{path.split('/')[-1]}"
            )
        
        self.refresh_projects()
    
    def open_project(self):
        """Abre el proyecto seleccionado con la aplicación predeterminada."""
        proj = self.cb_projects.currentText()
        
        if not proj or proj == "(ninguno)":
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "Selecciona un proyecto."
            )
            return
        
        self.project_manager.open_project(self.mode, proj)
    
    def open_projects_folder(self):
        """Abre la carpeta de proyectos en el explorador."""
        self.project_manager.open_projects_folder(self.mode)
    
    def insert_message_dialog(self):
        """Muestra diálogo para insertar un nuevo mensaje."""
        dlg = NewMessageDialog(mode=self.mode, parent=self)
        
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            rows = dlg.parsed_rows
            self.parsed_rows.extend(rows)
            self.populate_table(self.parsed_rows)
            self.btn_save.setEnabled(len(self.parsed_rows) > 0)
            self.status.showMessage(f"{len(self.parsed_rows)} filas listas para guardar.")
    
    def populate_table(self, rows):
        """
        Puebla la tabla con las filas parseadas.
        Mapea alias a nombres maestros y unidades a unidades registradas.
        """
        self.table.setRowCount(0)
        self.stock_manager.refresh()
        
        for r in rows:
            idx = self.table.rowCount()
            self.table.insertRow(idx)
            
            # Obtener información del producto
            alias = (r.get('PRODUCTO') or "").strip()
            unit = (r.get('UNIDAD') or "").strip().upper()
            quantity = r.get('CANTIDAD') or 0
            forma_pago = r.get('FORMA DE PAGO') or ""
            
            # Mapeo de alias y unidad
            product_id, master_name = self.stock_manager.get_product_master_info(alias)
            _, mapped_unit_name = self.stock_manager.get_base_quantity(
                product_id, unit, quantity
            ) if product_id else (None, None)
            
            # Validar forma de pago
            if forma_pago:
                forma_pago = self.stock_manager.validate_forma_pago(forma_pago)
            
            display_name = master_name if master_name else alias
            display_unit = mapped_unit_name if mapped_unit_name else unit
            
            # Preparar fila con datos mapeados
            temp_row = r.copy()
            temp_row['PRODUCTO'] = display_name
            temp_row['UNIDAD'] = display_unit
            temp_row['FORMA DE PAGO'] = forma_pago
            
            # Llenar celdas
            for c, key in enumerate(self.headers):
                val = temp_row.get(key, "")
                item = QtWidgets.QTableWidgetItem(str(val))
                
                # Hacer PRODUCTO y UNIDAD de solo lectura
                if key in ("PRODUCTO", "UNIDAD"):
                    item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
                
                # Alinear números a la derecha
                if key in ("CANTIDAD", "PRECIO UNITARIO", "PRECIO TOTAL"):
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                
                self.table.setItem(idx, c, item)
            
            # Botón eliminar
            btn = QtWidgets.QPushButton("Eliminar")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(lambda ch, b=btn: self.on_delete_button_clicked(b))
            self.table.setCellWidget(idx, len(self.headers), btn)
        
        self.table.resizeColumnsToContents()
    
    def on_delete_button_clicked(self, btn):
        """Maneja el clic en el botón eliminar de una fila."""
        col = len(self.headers)
        row_to_del = None
        
        # Encontrar la fila del botón
        for r in range(self.table.rowCount()):
            w = self.table.cellWidget(r, col)
            if w is btn:
                row_to_del = r
                break
        
        if row_to_del is None:
            return
        
        # Confirmar eliminación
        res = QtWidgets.QMessageBox.question(
            self, 
            "Confirmar eliminación", 
            "¿Eliminar esta fila?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if res != QtWidgets.QMessageBox.Yes:
            return
        
        # Eliminar fila
        if 0 <= row_to_del < len(self.parsed_rows):
            del self.parsed_rows[row_to_del]
        
        self.table.removeRow(row_to_del)
        self.status.showMessage(f"Fila eliminada. Quedan {len(self.parsed_rows)} filas.")
        self.btn_save.setEnabled(len(self.parsed_rows) > 0)
    
    def save_rows_to_project(self):
        """Guarda las filas en el proyecto seleccionado y actualiza el stock."""
        proj = self.cb_projects.currentText()
        
        if not proj or proj == "(ninguno)":
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "Selecciona un proyecto antes de guardar."
            )
            return
        
        if not self.parsed_rows:
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "No hay filas para guardar."
            )
            return
        
        if not self.stock_manager:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error", 
                "StockManager no está inicializado."
            )
            return
        
        # Validar y mapear
        errored_rows = []
        updates_to_make = []
        mapped_rows_for_save = []
        
        self.stock_manager.refresh()
        
        for i, row in enumerate(self.parsed_rows):
            alias = (row.get('PRODUCTO') or "").strip()
            unit = (row.get('UNIDAD') or "").strip().upper()
            quantity = row.get('CANTIDAD') or 0
            
            if not alias:
                errored_rows.append(f"Fila {i+1}: No tiene nombre de producto.")
                continue
            
            if not unit:
                errored_rows.append(f"Fila {i+1} ({alias}): No tiene UNIDAD.")
                continue
            
            if quantity == 0:
                continue
            
            # Mapear alias a ID y nombre maestro
            product_id, master_name = self.stock_manager.get_product_master_info(alias)
            
            if product_id is None:
                errored_rows.append(
                    f"Fila {i+1}: Alias '{row.get('PRODUCTO')}' no reconocido.\n"
                    f"Revisa 'PRODUCTOS_ALIASES.xlsx'."
                )
                continue
            
            # Mapear unidad a cantidad base
            base_quantity, mapped_unit_name = self.stock_manager.get_base_quantity(
                product_id, unit, quantity
            )
            
            if base_quantity is None:
                errored_rows.append(
                    f"Fila {i+1} ({alias}): Unidad '{unit}' no reconocida.\n"
                    f"Revisa 'PRODUCTOS_UNIDADES.xlsx'."
                )
                continue
            
            # Agregar a las actualizaciones
            updates_to_make.append({
                'id': product_id, 
                'qty': base_quantity, 
                'row_idx': i
            })
            
            # Preparar fila para guardar
            mapped_row = row.copy()
            mapped_row['PRODUCTO'] = master_name
            mapped_row['UNIDAD'] = mapped_unit_name
            
            # Validar forma de pago
            if mapped_row.get('FORMA DE PAGO'):
                mapped_row['FORMA DE PAGO'] = self.stock_manager.validate_forma_pago(
                    mapped_row['FORMA DE PAGO']
                )
            
            mapped_rows_for_save.append(mapped_row)
        
        # Si hay errores, mostrarlos y abortar
        if errored_rows:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error de Validación",
                "No se puede guardar. Errores encontrados:\n\n" + 
                "\n".join(errored_rows) + 
                "\n\nCorrige los mensajes o los archivos de configuración."
            )
            return
        
        # Guardar
        try:
            # 1. Guardar en Excel
            self.project_manager.append_rows(self.mode, proj, mapped_rows_for_save)
            
            # 2. Actualizar stock
            self.stock_manager.apply_batch_updates(updates_to_make, self.mode)
            
            # 3. Éxito
            QtWidgets.QMessageBox.information(
                self, 
                "Guardado Completo",
                MSG_ROWS_SAVED.format(len(mapped_rows_for_save), proj)
            )
            
            # 4. Limpiar tabla
            self.parsed_rows = []
            self.table.setRowCount(0)
            self.btn_save.setEnabled(False)
            self.status.showMessage("Guardado y Stock actualizado.")
            
            # 5. Emitir señal
            self.stock_updated.emit()
            
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self, 
                "Error", 
                f"Ocurrió un error al guardar:\n{e}"
            )
            traceback.print_exc()