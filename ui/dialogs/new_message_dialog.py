"""
Diálogo para insertar un nuevo mensaje.
Permite pegar mensajes de WhatsApp/texto y parsearlos automáticamente.
"""

from PyQt5 import QtWidgets

from parsers.message_parser import parse_message_generic
from models.stock_manager import StockManager


class NewMessageDialog(QtWidgets.QDialog):
    """
    Diálogo para insertar y previsualizar mensajes de entrada.
    """
    
    def __init__(self, mode="salidas", parent=None):
        super().__init__(parent)
        self.mode = mode
        self.setWindowTitle(f"Insertar nuevo mensaje ({'Salidas' if mode == 'salidas' else 'Entradas'})")
        self.resize(700, 520)
        self.parsed_rows = []
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        """Configura la interfaz del diálogo."""
        layout = QtWidgets.QVBoxLayout(self)
        
        # Label instructivo
        lbl = QtWidgets.QLabel(
            "Pega aquí el mensaje (formato etiquetado). Puedes incluir varios bloques PRODUCTO:"
        )
        layout.addWidget(lbl)
        
        # Text edit para el mensaje
        self.te = QtWidgets.QTextEdit()
        self.te.setPlaceholderText(self._get_placeholder())
        layout.addWidget(self.te)
        
        # Botones
        button_layout = QtWidgets.QHBoxLayout()
        self.btn_preview = QtWidgets.QPushButton("Previsualizar")
        self.btn_cancel = QtWidgets.QPushButton("Cancelar")
        button_layout.addWidget(self.btn_preview)
        button_layout.addWidget(self.btn_cancel)
        layout.addLayout(button_layout)
    
    def _get_placeholder(self):
        """Retorna el texto de placeholder según el modo."""
        if self.mode == "salidas":
            return (
                "Vendedor : Juan Perez\n"
                "Fecha : 01/02/2025\n"
                "Cliente : NOMBRE\n"
                "Ruc : 12345678\n"
                "Direccion : LUGAR\n"
                "Forma de Pago : Contado\n\n"
                "Producto : 10 Cajas vasos blancos\n"
                "Precio Unitario : 80\n\n"
                "Producto : 20 Millar brochetas bambu\n"
                "Precio Unitario : 140\n\n"
                "--- O TAMBIÉN ---\n\n"
                "Producto: vasos blancos\n"
                "Cantidad: 10\n"
                "Unidad: Cajas\n"
                "Precio Unitario: 80\n\n"
                "--- CON TOLERANCIA A ERRORES ---\n\n"
                "Vndedor ; Juan (error ortográfico)\n"
                "Fcha : 01/02/2025\n"
                "Prodcto : 5 CAJS vasos (error en unidad)\n"
                "Precio ; 100\n"
                "Forma Pago ; Credito 5 dias"
            )
        else:
            return (
                "Fecha : 01/02/2025\n"
                "Proveedor : NOMBRE\n"
                "Forma de Pago : Contado\n\n"
                "Producto : 100 Cajas papel X\n"
                "Precio Unitario : 50\n\n"
                "Producto : 20 Paquetes rollo Y\n"
                "Precio Unitario : 120"
            )
    
    def _connect_signals(self):
        """Conecta las señales de los botones."""
        self.btn_preview.clicked.connect(self.on_preview)
        self.btn_cancel.clicked.connect(self.reject)
    
    def on_preview(self):
        """Procesa el mensaje y muestra la previsualización."""
        text = self.te.toPlainText().strip()
        
        if not text:
            QtWidgets.QMessageBox.warning(
                self, 
                "Atención", 
                "Pega el mensaje primero."
            )
            return
        
        # Parsear el mensaje
        rows = parse_message_generic(text, mode=self.mode)
        
        if not rows:
            QtWidgets.QMessageBox.warning(
                self, 
                "No detectado", 
                "No se extrajeron productos, revisa el formato."
            )
            return
        
        self.parsed_rows = rows
        
        # Generar previsualización con nombres maestros y unidades mapeadas
        preview = self._generate_preview(rows)
        
        # Mostrar diálogo de confirmación
        dlg = QtWidgets.QMessageBox(self)
        dlg.setWindowTitle("Previsualización")
        dlg.setText(
            f"Se detectaron {len(rows)} filas de productos.\n"
            f"Los nombres y unidades *oficiales* aparecerán en el Excel:\n\n{preview}"
        )
        dlg.setStandardButtons(QtWidgets.QMessageBox.Ok | QtWidgets.QMessageBox.Cancel)
        
        res = dlg.exec_()
        if res == QtWidgets.QMessageBox.Ok:
            self.accept()
    
    def _generate_preview(self, rows):
        """
        Genera el texto de previsualización con mapeo de productos y unidades.
        
        Args:
            rows (list): Lista de diccionarios con los datos parseados
            
        Returns:
            str: Texto de previsualización
        """
        sm = StockManager()
        sm.refresh()
        
        preview = ""
        
        for r in rows:
            alias = (r.get('PRODUCTO') or "").strip()
            unit = (r.get('UNIDAD') or "").strip().upper()
            quantity = r.get('CANTIDAD') or 0
            forma_pago = r.get('FORMA DE PAGO') or ""
            
            # Mapear alias a nombre maestro
            product_id, master_name = sm.get_product_master_info(alias)
            
            # Mapear unidad a unidad registrada
            _, mapped_unit_name = sm.get_base_quantity(product_id, unit, quantity) if product_id else (None, None)
            
            # Validar forma de pago
            if forma_pago:
                forma_pago = sm.validate_forma_pago(forma_pago)
            
            display_name = master_name if master_name else alias
            display_unit = mapped_unit_name if mapped_unit_name else unit
            
            if self.mode == "salidas":
                preview += (
                    f"V:{r['VENDEDOR']} | F:{r['FECHA']} | C:{r['CLIENTE']} | "
                    f"P:{display_name} | Q:{r['CANTIDAD']} {display_unit} | "
                    f"PU:{r['PRECIO UNITARIO']} | FP:{forma_pago}\n"
                )
            else:
                preview += (
                    f"F:{r['FECHA']} | P:{r['PROVEEDOR']} | P:{display_name} | "
                    f"Q:{r['CANTIDAD']} {display_unit} | PU:{r['PRECIO UNITARIO']} | "
                    f"FP:{forma_pago}\n"
                )
        
        return preview