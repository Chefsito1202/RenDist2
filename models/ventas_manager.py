"""
Gestor de Ventas - Crea resúmenes de ventas desde salidas detalladas.
Maneja campos de pago: Efectivo, Depósito, Debe.
ACTUALIZADO: Preserva ediciones manuales al regenerar (smart merge).
VERSIÓN CORREGIDA: Maneja correctamente SINCRONIZADO.
"""

import os
import pandas as pd
from datetime import datetime

from config.settings import projects_dir_for, HEADERS_SALIDAS
from utils.excel_utils import read_excel_safe, write_excel_safe


# Headers para la tabla de ventas (resumen)
VENTAS_HEADERS = [
    "VENDEDOR",
    "FECHA", 
    "CLIENTE",
    "RUC",
    "DIRECCIÓN",
    "IMPORTE",
    "FORMA DE PAGO",
    "EFECTIVO",
    "DEPÓSITO",
    "DEBE",
    "SINCRONIZADO"  # NUEVA COLUMNA para control
]


class VentasManager:
    """
    Gestor de ventas (resúmenes de salidas).
    """
    
    def __init__(self, project_name):
        """
        Args:
            project_name (str): Nombre del proyecto (ej. 'MARZO_2025')
        """
        self.project_name = project_name
        self.ventas_file = self._get_ventas_filepath()
        self._ensure_file_exists()
    
    def _get_ventas_filepath(self):
        """Retorna la ruta del archivo de ventas."""
        return os.path.join(
            projects_dir_for("salidas"), 
            f"VENTAS_{self.project_name}.xlsx"
        )
    
    def _ensure_file_exists(self):
        """Crea el archivo de ventas si no existe."""
        if not os.path.exists(self.ventas_file):
            df = pd.DataFrame(columns=VENTAS_HEADERS)
            write_excel_safe(df, self.ventas_file, columns=VENTAS_HEADERS)
    
    def generate_ventas_from_salidas(self, salidas_file):
        """
        Genera resúmenes de ventas desde el archivo de salidas detalladas.
        Agrupa por (VENDEDOR, FECHA, CLIENTE, RUC, DIRECCIÓN, FORMA DE PAGO).
        
        Args:
            salidas_file (str): Ruta del archivo de salidas detalladas
            
        Returns:
            list: Lista de diccionarios con resúmenes de ventas
        """
        df = read_excel_safe(salidas_file)
        
        if df.empty:
            return []
        
        # Asegurar que tenemos todas las columnas necesarias
        required_cols = ["VENDEDOR", "FECHA", "CLIENTE", "RUC", "DIRECCIÓN", 
                        "FORMA DE PAGO", "PRECIO TOTAL"]
        
        for col in required_cols:
            if col not in df.columns:
                df[col] = ""
        
        # Convertir PRECIO TOTAL a numérico
        df["PRECIO TOTAL"] = pd.to_numeric(df["PRECIO TOTAL"], errors='coerce').fillna(0)
        
        # Agrupar por venta (una venta puede tener múltiples productos)
        group_cols = ["VENDEDOR", "FECHA", "CLIENTE", "RUC", "DIRECCIÓN", "FORMA DE PAGO"]
        
        ventas = []
        
        for group_vals, group_df in df.groupby(group_cols, dropna=False):
            importe = group_df["PRECIO TOTAL"].sum()
            
            venta = {
                "VENDEDOR": group_vals[0] if pd.notna(group_vals[0]) else "",
                "FECHA": group_vals[1] if pd.notna(group_vals[1]) else "",
                "CLIENTE": group_vals[2] if pd.notna(group_vals[2]) else "",
                "RUC": group_vals[3] if pd.notna(group_vals[3]) else "",
                "DIRECCIÓN": group_vals[4] if pd.notna(group_vals[4]) else "",
                "IMPORTE": round(importe, 2),
                "FORMA DE PAGO": group_vals[5] if pd.notna(group_vals[5]) else "",
                "EFECTIVO": "",
                "DEPÓSITO": "",
                "DEBE": "",
                "SINCRONIZADO": ""
            }
            
            ventas.append(venta)
        
        return ventas
    
    def append_ventas(self, ventas):
        """
        Agrega ventas al archivo de ventas.
        
        Args:
            ventas (list): Lista de diccionarios con ventas
            
        Returns:
            bool: True si se agregó correctamente
        """
        if not ventas:
            return True
        
        try:
            # Leer ventas existentes
            df_existing = read_excel_safe(self.ventas_file)
            
            if df_existing.empty:
                df_existing = pd.DataFrame(columns=VENTAS_HEADERS)
            
            # Crear DF con nuevas ventas
            df_new = pd.DataFrame(ventas, columns=VENTAS_HEADERS)
            
            # Convertir columna IMPORTE a numérico
            df_new["IMPORTE"] = pd.to_numeric(df_new["IMPORTE"], errors='coerce').fillna(0)
            
            # Concatenar
            df_out = pd.concat([df_existing, df_new], ignore_index=True)
            
            # Guardar
            write_excel_safe(df_out, self.ventas_file, columns=VENTAS_HEADERS)
            
            return True
            
        except Exception as e:
            print(f"Error agregando ventas: {e}")
            return False
    
    def regenerate_ventas_preserving_edits(self, salidas_file):
        """
        Regenera las ventas PRESERVANDO las ediciones manuales.
        
        CRÍTICO: Esta versión maneja correctamente NaN y preserva SINCRONIZADO.
        
        Args:
            salidas_file (str): Ruta del archivo de salidas detalladas
            
        Returns:
            tuple: (success: bool, message: str, num_preserved: int, num_new: int)
        """
        try:
            print("\n" + "="*70)
            print("REGENERACIÓN INTELIGENTE DE VENTAS")
            print("="*70)
            
            # 1. Leer ventas existentes
            df_existing = read_excel_safe(self.ventas_file)
            print(f"✓ Ventas existentes leídas: {len(df_existing)} filas")
            
            # 2. Generar nuevas ventas desde salidas
            ventas_nuevas = self.generate_ventas_from_salidas(salidas_file)
            
            if not ventas_nuevas:
                return False, "No se generaron ventas desde el archivo de salidas", 0, 0
            
            print(f"✓ Ventas generadas desde salidas: {len(ventas_nuevas)} ventas")
            
            # 3. Crear DataFrame con ventas nuevas
            df_new = pd.DataFrame(ventas_nuevas)
            
            # Asegurar todas las columnas
            for col in VENTAS_HEADERS:
                if col not in df_new.columns:
                    df_new[col] = ''
            
            df_new = df_new[VENTAS_HEADERS]  # Reordenar
            
            # 4. Si no hay ventas existentes, usar las nuevas directamente
            if df_existing.empty:
                write_excel_safe(df_new, self.ventas_file, columns=VENTAS_HEADERS)
                return True, "Ventas generadas (sin datos previos)", 0, len(df_new)
            
            # Asegurar columna SINCRONIZADO en existentes
            if 'SINCRONIZADO' not in df_existing.columns:
                df_existing['SINCRONIZADO'] = ''
            
            # 5. Función auxiliar para manejar NaN
            def safe_str(val):
                """Convierte valor a string manejando NaN"""
                if pd.isna(val):
                    return ''
                s = str(val).strip()
                if s.upper() in ('NAN', 'NONE'):
                    return ''
                return s
            
            # 6. Crear clave única
            def make_key(row):
                v = safe_str(row.get('VENDEDOR', ''))
                f = safe_str(row.get('FECHA', ''))
                c = safe_str(row.get('CLIENTE', ''))
                r = safe_str(row.get('RUC', ''))
                return f"{v}|{f}|{c}|{r}".upper()
            
            # 7. Crear diccionario de ediciones existentes
            ediciones = {}
            
            print("\n📋 Leyendo ediciones existentes:")
            for idx, row in df_existing.iterrows():
                key = make_key(row)
                cliente = safe_str(row.get('CLIENTE', 'N/A'))
                
                ediciones[key] = {
                    'EFECTIVO': safe_str(row.get('EFECTIVO', '')),
                    'DEPÓSITO': safe_str(row.get('DEPÓSITO', '')),
                    'DEBE': safe_str(row.get('DEBE', '')),
                    'SINCRONIZADO': safe_str(row.get('SINCRONIZADO', ''))
                }
                
                sync_val = ediciones[key]['SINCRONIZADO']
                if sync_val:
                    print(f"  {cliente:20} | SYNC: '{sync_val}'")
            
            # 8. Aplicar ediciones a ventas nuevas
            print("\n🔄 Aplicando merge...")
            num_preserved = 0
            num_new = 0
            
            for idx in range(len(df_new)):
                key = make_key(df_new.iloc[idx])
                cliente = safe_str(df_new.iloc[idx].get('CLIENTE', 'N/A'))
                
                if key in ediciones:
                    # MATCH: Aplicar ediciones
                    edit = ediciones[key]
                    
                    df_new.at[idx, 'EFECTIVO'] = edit['EFECTIVO']
                    df_new.at[idx, 'DEPÓSITO'] = edit['DEPÓSITO']
                    df_new.at[idx, 'DEBE'] = edit['DEBE']
                    df_new.at[idx, 'SINCRONIZADO'] = edit['SINCRONIZADO']
                    
                    sync_val = edit['SINCRONIZADO']
                    if sync_val:
                        print(f"  ✓ {cliente:20} | Preservando SYNC: '{sync_val}'")
                    
                    num_preserved += 1
                else:
                    # NO MATCH: Venta nueva
                    print(f"  + {cliente:20} | Nueva venta")
                    num_new += 1
            
            # 9. Verificar antes de guardar
            print("\n🔍 Verificación final:")
            for idx in range(len(df_new)):
                cliente = safe_str(df_new.iloc[idx].get('CLIENTE', 'N/A'))
                sync_val = safe_str(df_new.iloc[idx].get('SINCRONIZADO', ''))
                print(f"  Fila {idx}: {cliente:20} | SYNC: '{sync_val}'")
            
            # 10. Guardar
            write_excel_safe(df_new, self.ventas_file, columns=VENTAS_HEADERS)
            print(f"\n✅ Guardado: {self.ventas_file}")
            print("="*70 + "\n")
            
            mensaje = (
                f"Ventas regeneradas exitosamente:\n"
                f"• {num_preserved} ventas con ediciones preservadas\n"
                f"• {num_new} ventas nuevas agregadas\n"
                f"• Total: {len(df_new)} ventas"
            )
            
            return True, mensaje, num_preserved, num_new
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, f"Error en regeneración: {e}", 0, 0
    
    def get_ventas_df(self):
        """Retorna el DataFrame de ventas."""
        df = read_excel_safe(self.ventas_file)
        
        if df.empty:
            return pd.DataFrame(columns=VENTAS_HEADERS)
        
        return df
    
    def update_pago(self, row_index, efectivo, deposito, debe):
        """Actualiza los campos de pago de una venta."""
        try:
            df = read_excel_safe(self.ventas_file)
            
            if df.empty or row_index >= len(df):
                return False
            
            df.at[row_index, "EFECTIVO"] = efectivo
            df.at[row_index, "DEPÓSITO"] = deposito
            df.at[row_index, "DEBE"] = debe
            
            write_excel_safe(df, self.ventas_file, columns=VENTAS_HEADERS)
            
            return True
            
        except Exception as e:
            print(f"Error actualizando pago: {e}")
            return False
    
    def get_ventas_con_deuda(self):
        """Retorna las ventas que tienen deuda (DEBE != vacío)."""
        df = self.get_ventas_df()
        
        if df.empty:
            return []
        
        # Filtrar ventas con DEBE no vacío
        df_deuda = df[df["DEBE"].notna() & (df["DEBE"] != "")]
        
        ventas_deuda = []
        
        for idx, row in df_deuda.iterrows():
            # Calcular monto de deuda
            debe_val = str(row["DEBE"]).strip().upper()
            
            if debe_val == "X":
                monto_debe = row["IMPORTE"]
            else:
                try:
                    monto_debe = float(debe_val)
                except:
                    monto_debe = row["IMPORTE"]
            
            venta = {
                "VENDEDOR": row["VENDEDOR"],
                "FECHA": row["FECHA"],
                "CLIENTE": row["CLIENTE"],
                "RUC": row["RUC"],
                "DIRECCIÓN": row["DIRECCIÓN"],
                "IMPORTE": row["IMPORTE"],
                "FORMA DE PAGO": row["FORMA DE PAGO"],
                "DEBE": monto_debe
            }
            
            ventas_deuda.append(venta)
        
        return ventas_deuda
    
    def marcar_ventas_como_sincronizadas(self, ventas_sincronizadas):
        """
        Marca las ventas especificadas como sincronizadas en el Excel.
        """
        if not ventas_sincronizadas:
            return True
        
        try:
            df = read_excel_safe(self.ventas_file)
            
            if df.empty:
                return False
            
            # Asegurar columna SINCRONIZADO
            if 'SINCRONIZADO' not in df.columns:
                df['SINCRONIZADO'] = ''
            
            # Función auxiliar
            def safe_str(val):
                if pd.isna(val):
                    return ''
                s = str(val).strip()
                return '' if s.upper() in ('NAN', 'NONE') else s
            
            # Crear claves
            def make_key(row):
                v = safe_str(row.get('VENDEDOR', ''))
                f = safe_str(row.get('FECHA', ''))
                c = safe_str(row.get('CLIENTE', ''))
                r = safe_str(row.get('RUC', ''))
                return f"{v}|{f}|{c}|{r}".upper()
            
            # Claves de ventas a marcar
            keys_to_mark = {make_key(v) for v in ventas_sincronizadas}
            
            # Marcar
            fecha_sync = datetime.now().strftime("%d/%m/%Y %H:%M")
            
            for idx in range(len(df)):
                key = make_key(df.iloc[idx])
                if key in keys_to_mark:
                    df.at[idx, 'SINCRONIZADO'] = f"✓ {fecha_sync}"
            
            # Guardar
            write_excel_safe(df, self.ventas_file, columns=VENTAS_HEADERS)
            
            return True
            
        except Exception as e:
            print(f"Error marcando ventas: {e}")
            return False