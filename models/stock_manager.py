"""
Gestor de Stock - Maneja inventario, productos, alias y unidades.
Incluye fuzzy matching para tolerancia a errores ortográficos.
"""

import time
import traceback
from datetime import datetime
import pandas as pd

from config.settings import (
    STOCK_FILE, ALIASES_FILE, UNITS_FILE, FORMAS_PAGO_FILE,
    STOCK_HEADERS, ALIASES_HEADERS, UNITS_HEADERS, FORMAS_PAGO_HEADERS,
    FUZZY_THRESHOLD_ALIAS, FUZZY_THRESHOLD_UNIT, FUZZY_THRESHOLD_MASTER,
    FUZZY_THRESHOLD_FORMA_PAGO, projects_dir_for
)
from utils.excel_utils import read_excel_safe, write_excel_safe
from utils.fuzzy_matching import (
    normalize_text, fuzzy_match, fuzzy_match_with_plurals
)


class StockManager:
    """
    Gestor centralizado del inventario y productos.
    """
    
    def __init__(self):
        self.df_stock = pd.DataFrame()
        self.df_aliases = pd.DataFrame()
        self.df_units = pd.DataFrame()
        self.df_formas_pago = pd.DataFrame()
        self.refresh()
    
    def refresh(self):
        """Recarga todos los DataFrames desde los archivos Excel."""
        self.df_stock = self._load_stock()
        self.df_aliases = self._load_aliases()
        self.df_units = self._load_units()
        self.df_formas_pago = self._load_formas_pago()
        print("StockManager: DataFrames recargados")
    
    def _load_stock(self):
        """Carga el archivo de stock con normalización."""
        df = read_excel_safe(STOCK_FILE, dtype={
            'ID_PRODUCTO': str,
            'CANTIDAD_INICIAL': float,
            'ENTRADAS': float,
            'SALIDAS': float,
            'STOCK_ACTUAL': float
        })
        
        if df.empty:
            return pd.DataFrame(columns=STOCK_HEADERS)
        
        if "ID_PRODUCTO" in df.columns:
            df["ID_PRODUCTO"] = df["ID_PRODUCTO"].astype(str).str.strip()
        
        return df
    
    def _load_aliases(self):
        """Carga el archivo de alias con normalización."""
        df = read_excel_safe(ALIASES_FILE)
        
        if df.empty:
            return pd.DataFrame(columns=ALIASES_HEADERS)
        
        if "ID_PRODUCTO" in df.columns:
            df["ID_PRODUCTO"] = df["ID_PRODUCTO"].astype(str).str.strip()
        
        if "ALIAS" in df.columns:
            # Normalizar alias: minúsculas, sin espacios extra
            df["ALIAS"] = df["ALIAS"].apply(lambda x: normalize_text(x) if pd.notna(x) else "")
        
        return df
    
    def _load_units(self):
        """Carga el archivo de unidades con normalización."""
        df = read_excel_safe(UNITS_FILE)
        
        if df.empty:
            return pd.DataFrame(columns=UNITS_HEADERS)
        
        if "ID_PRODUCTO" in df.columns:
            df["ID_PRODUCTO"] = df["ID_PRODUCTO"].astype(str).str.strip()
        
        if "UNIDAD_MENSAJE" in df.columns:
            # Normalizar unidades: mayúsculas, sin espacios extra
            df["UNIDAD_MENSAJE"] = df["UNIDAD_MENSAJE"].astype(str).str.upper().str.strip()
        
        return df
    
    def _load_formas_pago(self):
        """Carga el archivo de formas de pago con normalización."""
        df = read_excel_safe(FORMAS_PAGO_FILE)
        
        if df.empty:
            return pd.DataFrame(columns=FORMAS_PAGO_HEADERS)
        
        if "FORMA_PAGO" in df.columns:
            # Normalizar: primera letra mayúscula
            df["FORMA_PAGO"] = df["FORMA_PAGO"].astype(str).str.strip().str.title()
        
        return df
    
    def get_product_master_info(self, alias_str):
        """
        Busca un alias y devuelve ID_PRODUCTO y PRODUCTO_MAESTRO.
        Usa fuzzy matching para tolerancia a errores.
        
        Args:
            alias_str (str): Alias del producto
            
        Returns:
            tuple: (ID_PRODUCTO, PRODUCTO_MAESTRO) o (None, None)
        """
        if self.df_aliases.empty or self.df_stock.empty:
            return None, None
        
        alias_norm = normalize_text(alias_str)
        
        # Intento 1: Coincidencia exacta
        result = self.df_aliases[self.df_aliases["ALIAS"] == alias_norm]
        
        if result.empty:
            # Intento 2: Fuzzy matching
            registered_aliases = self.df_aliases["ALIAS"].tolist()
            matched_alias, ratio = fuzzy_match(
                alias_norm, 
                registered_aliases, 
                threshold=FUZZY_THRESHOLD_ALIAS
            )
            
            if matched_alias:
                result = self.df_aliases[self.df_aliases["ALIAS"] == matched_alias]
                print(f"StockManager: Alias fuzzy match: '{alias_str}' -> '{matched_alias}' (ratio: {ratio:.2f})")
        
        if not result.empty:
            product_id = result.iloc[0]["ID_PRODUCTO"]
            
            # Buscar nombre maestro
            master_row = self.df_stock[self.df_stock["ID_PRODUCTO"] == product_id]
            if not master_row.empty:
                return product_id, master_row.iloc[0]["PRODUCTO_MAESTRO"]
        
        return None, None
    
    def get_product_id_by_master_name(self, master_name_str):
        """
        Busca un producto por su NOMBRE MAESTRO.
        Útil para recálculo de stock desde archivos de movimientos.
        
        Args:
            master_name_str (str): Nombre maestro del producto
            
        Returns:
            str: ID_PRODUCTO o None
        """
        if self.df_stock.empty:
            return None
        
        master_norm = master_name_str.strip().upper()
        
        # Normalizar columna para comparación
        df_norm = self.df_stock.copy()
        df_norm["PRODUCTO_MAESTRO_NORM"] = df_norm["PRODUCTO_MAESTRO"].astype(str).str.upper().str.strip()
        
        # Coincidencia exacta
        result = df_norm[df_norm["PRODUCTO_MAESTRO_NORM"] == master_norm]
        
        if not result.empty:
            return result.iloc[0]["ID_PRODUCTO"]
        
        # Fuzzy matching
        registered_names = df_norm["PRODUCTO_MAESTRO_NORM"].tolist()
        matched_name, ratio = fuzzy_match(
            master_norm,
            registered_names,
            threshold=FUZZY_THRESHOLD_MASTER
        )
        
        if matched_name:
            result = df_norm[df_norm["PRODUCTO_MAESTRO_NORM"] == matched_name]
            if not result.empty:
                print(f"StockManager: Nombre maestro fuzzy match: '{master_name_str}' -> '{matched_name}' (ratio: {ratio:.2f})")
                return result.iloc[0]["ID_PRODUCTO"]
        
        return None
    
    def get_base_quantity(self, product_id, unit_str, quantity):
        """
        Convierte cantidad en unidad del mensaje a cantidad en unidad base.
        Usa fuzzy matching y tolerancia a plurales.
        
        Args:
            product_id (str): ID del producto
            unit_str (str): Unidad del mensaje
            quantity (float): Cantidad
            
        Returns:
            tuple: (cantidad_base, unidad_registrada) o (None, None)
        """
        if self.df_units.empty or not product_id:
            return None, None
        
        unit_norm = unit_str.strip().upper()
        
        # Filtrar unidades para este producto
        units_for_product = self.df_units[self.df_units["ID_PRODUCTO"] == product_id]
        if units_for_product.empty:
            return None, None
        
        registered_units = units_for_product["UNIDAD_MENSAJE"].tolist()
        
        # Intento 1: Coincidencia exacta
        if unit_norm in registered_units:
            result = units_for_product[units_for_product["UNIDAD_MENSAJE"] == unit_norm]
            factor = pd.to_numeric(result.iloc[0]["FACTOR_A_BASE"], errors='coerce')
            if not pd.isna(factor):
                return float(quantity) * factor, result.iloc[0]["UNIDAD_MENSAJE"]
        
        # Intento 2: Fuzzy matching con plurales
        matched_unit, ratio = fuzzy_match_with_plurals(
            unit_norm,
            registered_units,
            threshold=FUZZY_THRESHOLD_UNIT
        )
        
        if matched_unit:
            result = units_for_product[units_for_product["UNIDAD_MENSAJE"] == matched_unit]
            factor = pd.to_numeric(result.iloc[0]["FACTOR_A_BASE"], errors='coerce')
            if not pd.isna(factor):
                print(f"StockManager: Unidad fuzzy match: '{unit_str}' -> '{matched_unit}' (ratio: {ratio:.2f})")
                return float(quantity) * factor, result.iloc[0]["UNIDAD_MENSAJE"]
        
        return None, None
    
    def validate_forma_pago(self, forma_pago_str):
        """
        Valida y normaliza una forma de pago.
        Usa fuzzy matching contra el archivo FORMAS_DE_PAGO.xlsx
        
        Args:
            forma_pago_str (str): Forma de pago del mensaje
            
        Returns:
            str: Forma de pago normalizada o el string original si no hay match
        """
        if self.df_formas_pago.empty or not forma_pago_str:
            return forma_pago_str
        
        registered_formas = self.df_formas_pago["FORMA_PAGO"].tolist()
        
        matched_forma, ratio = fuzzy_match(
            forma_pago_str,
            registered_formas,
            threshold=FUZZY_THRESHOLD_FORMA_PAGO
        )
        
        if matched_forma:
            if ratio < 1.0:
                print(f"StockManager: Forma de pago fuzzy match: '{forma_pago_str}' -> '{matched_forma}' (ratio: {ratio:.2f})")
            return matched_forma
        
        return forma_pago_str
    
    def apply_batch_updates(self, updates, mode):
        """
        Aplica actualizaciones de stock en lote.
        
        Args:
            updates (list): Lista de dict {'id': ID_PRODUCTO, 'qty': cantidad_base}
            mode (str): 'entradas' o 'salidas'
            
        Returns:
            None
        """
        if not updates:
            return
        
        # Agregar cantidades por ID
        updates_agg = {}
        for item in updates:
            pid = item['id']
            qty = item['qty']
            updates_agg[pid] = updates_agg.get(pid, 0) + qty
        
        try:
            df = read_excel_safe(STOCK_FILE, dtype={
                'ID_PRODUCTO': str,
                'CANTIDAD_INICIAL': float,
                'ENTRADAS': float,
                'SALIDAS': float,
                'STOCK_ACTUAL': float
            })
            
            if "ID_PRODUCTO" not in df.columns:
                raise Exception("STOCK_MAESTRO.xlsx no tiene columna 'ID_PRODUCTO'")
            
            df = df.set_index("ID_PRODUCTO")
            
            col_to_update = 'ENTRADAS' if mode == 'entradas' else 'SALIDAS'
            
            for product_id, total_qty in updates_agg.items():
                if product_id in df.index:
                    current_value = df.loc[product_id, col_to_update]
                    if pd.isna(current_value):
                        current_value = 0.0
                    df.loc[product_id, col_to_update] = current_value + total_qty
                else:
                    print(f"⚠️ ID_PRODUCTO {product_id} no encontrado en STOCK_MAESTRO.xlsx")
            
            df = df.reset_index()
            
            # Recalcular stock actual
            df["CANTIDAD_INICIAL"] = pd.to_numeric(df["CANTIDAD_INICIAL"], errors='coerce').fillna(0)
            df["ENTRADAS"] = pd.to_numeric(df["ENTRADAS"], errors='coerce').fillna(0)
            df["SALIDAS"] = pd.to_numeric(df["SALIDAS"], errors='coerce').fillna(0)
            df["STOCK_ACTUAL"] = df["CANTIDAD_INICIAL"] + df["ENTRADAS"] - df["SALIDAS"]
            
            write_excel_safe(df, STOCK_FILE, columns=STOCK_HEADERS)
            self.refresh()
            
        except Exception as e:
            traceback.print_exc()
            raise Exception(f"Error actualizando STOCK_MAESTRO.xlsx: {e}")
    
    def recalculate_stock_from_movements(self, progress_callback=None):
        """
        Recalcula ENTRADAS y SALIDAS leyendo todos los archivos de movimientos.
        Mantiene CANTIDAD_INICIAL intacta.
        
        Args:
            progress_callback (callable): Función para reportar progreso
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            start_time = time.time()
            
            if progress_callback:
                progress_callback("🔄 Iniciando recálculo...")
            
            # Cargar stock
            df_stock = read_excel_safe(STOCK_FILE, dtype={
                'ID_PRODUCTO': str,
                'CANTIDAD_INICIAL': float,
                'ENTRADAS': float,
                'SALIDAS': float,
                'STOCK_ACTUAL': float
            })
            
            if df_stock.empty:
                raise Exception("STOCK_MAESTRO.xlsx está vacío")
            
            # Inicializar contadores
            movimientos = {}
            for pid in df_stock["ID_PRODUCTO"]:
                movimientos[pid] = {'entradas': 0.0, 'salidas': 0.0}
            
            # Procesar SALIDAS
            if progress_callback:
                progress_callback("📁 Procesando SALIDAS...")
            
            salidas_dir = projects_dir_for("salidas")
            import os
            salidas_files = [f for f in os.listdir(salidas_dir) if f.endswith('.xlsx')]
            
            total_salidas = 0
            for file in salidas_files:
                df = read_excel_safe(os.path.join(salidas_dir, file))
                if df.empty:
                    continue
                
                for idx, row in df.iterrows():
                    producto_nombre = str(row.get('PRODUCTO', '')).strip()
                    cantidad = pd.to_numeric(row.get('CANTIDAD', 0), errors='coerce') or 0
                    unidad = str(row.get('UNIDAD', '')).strip().upper()
                    
                    if not producto_nombre or cantidad == 0:
                        continue
                    
                    product_id = self.get_product_id_by_master_name(producto_nombre)
                    if not product_id:
                        continue
                    
                    base_qty, _ = self.get_base_quantity(product_id, unidad, cantidad)
                    if base_qty is None:
                        continue
                    
                    if product_id in movimientos:
                        movimientos[product_id]['salidas'] += base_qty
                        total_salidas += 1
            
            # Procesar ENTRADAS
            if progress_callback:
                progress_callback("📁 Procesando ENTRADAS...")
            
            entradas_dir = projects_dir_for("entradas")
            entradas_files = [f for f in os.listdir(entradas_dir) if f.endswith('.xlsx')]
            
            total_entradas = 0
            for file in entradas_files:
                df = read_excel_safe(os.path.join(entradas_dir, file))
                if df.empty:
                    continue
                
                for idx, row in df.iterrows():
                    producto_nombre = str(row.get('PRODUCTO', '')).strip()
                    cantidad = pd.to_numeric(row.get('CANTIDAD', 0), errors='coerce') or 0
                    unidad = str(row.get('UNIDAD', '')).strip().upper()
                    
                    if not producto_nombre or cantidad == 0:
                        continue
                    
                    product_id = self.get_product_id_by_master_name(producto_nombre)
                    if not product_id:
                        continue
                    
                    base_qty, _ = self.get_base_quantity(product_id, unidad, cantidad)
                    if base_qty is None:
                        continue
                    
                    if product_id in movimientos:
                        movimientos[product_id]['entradas'] += base_qty
                        total_entradas += 1
            
            # Actualizar DataFrame
            if progress_callback:
                progress_callback(f"📊 Actualizando stock...")
            
            df_stock = df_stock.set_index("ID_PRODUCTO")
            
            for product_id, movs in movimientos.items():
                if product_id in df_stock.index:
                    df_stock.loc[product_id, 'ENTRADAS'] = movs['entradas']
                    df_stock.loc[product_id, 'SALIDAS'] = movs['salidas']
            
            df_stock = df_stock.reset_index()
            
            # Recalcular STOCK_ACTUAL
            df_stock["CANTIDAD_INICIAL"] = pd.to_numeric(df_stock["CANTIDAD_INICIAL"], errors='coerce').fillna(0)
            df_stock["ENTRADAS"] = pd.to_numeric(df_stock["ENTRADAS"], errors='coerce').fillna(0)
            df_stock["SALIDAS"] = pd.to_numeric(df_stock["SALIDAS"], errors='coerce').fillna(0)
            df_stock["STOCK_ACTUAL"] = df_stock["CANTIDAD_INICIAL"] + df_stock["ENTRADAS"] - df_stock["SALIDAS"]
            
            # Guardar
            write_excel_safe(df_stock, STOCK_FILE, columns=STOCK_HEADERS)
            self.refresh()
            
            elapsed = time.time() - start_time
            
            message = f"Recálculo exitoso:\n"
            message += f"• {total_entradas} movimientos de entrada\n"
            message += f"• {total_salidas} movimientos de salida\n"
            message += f"• Tiempo: {elapsed:.2f}s"
            
            if progress_callback:
                progress_callback(f"✅ Completado en {elapsed:.2f}s")
            
            return True, message
            
        except Exception as e:
            traceback.print_exc()
            return False, f"Error en recálculo: {e}"
    
    def close_period(self):
        """
        Cierra el periodo actual: STOCK_ACTUAL -> CANTIDAD_INICIAL.
        Crea un backup automático.
        """
        try:
            df = read_excel_safe(STOCK_FILE, dtype={
                'ID_PRODUCTO': str,
                'CANTIDAD_INICIAL': float,
                'ENTRADAS': float,
                'SALIDAS': float,
                'STOCK_ACTUAL': float
            })
            
            if df.empty:
                return
            
            # Crear backup
            from config.settings import BASE_PROJECTS_DIR, SUBDIR_BACKUPS, ensure_dir
            import os
            
            backup_dir = os.path.join(BASE_PROJECTS_DIR, SUBDIR_BACKUPS)
            ensure_dir(backup_dir)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"STOCK_MAESTRO_Cierre_{timestamp}.xlsx"
            backup_path = os.path.join(backup_dir, backup_file)
            
            write_excel_safe(df, backup_path, columns=STOCK_HEADERS)
            print(f"✅ Backup creado: {backup_path}")
            
            # Cerrar periodo
            df["CANTIDAD_INICIAL"] = df["STOCK_ACTUAL"]
            df["ENTRADAS"] = 0.0
            df["SALIDAS"] = 0.0
            
            write_excel_safe(df, STOCK_FILE, columns=STOCK_HEADERS)
            self.refresh()
            
        except Exception as e:
            traceback.print_exc()
            raise Exception(f"Error al cerrar periodo: {e}")
    
    def get_stock_df(self):
        """Retorna el DataFrame de stock actual."""
        return self.df_stock