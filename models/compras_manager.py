"""
Gestor de Compras - Crea resúmenes de compras desde entradas detalladas.
Tabla simplificada: Fecha, Proveedor, Importe.
"""

import os
import pandas as pd

from config.settings import projects_dir_for
from utils.excel_utils import read_excel_safe, write_excel_safe


# Headers para la tabla de compras (resumen)
COMPRAS_HEADERS = [
    "FECHA",
    "PROVEEDOR", 
    "IMPORTE"
]


class ComprasManager:
    """
    Gestor de compras (resúmenes de entradas).
    """
    
    def __init__(self, project_name):
        """
        Args:
            project_name (str): Nombre del proyecto (ej. 'MARZO_2025')
        """
        self.project_name = project_name
        self.compras_file = self._get_compras_filepath()
        self._ensure_file_exists()
    
    def _get_compras_filepath(self):
        """Retorna la ruta del archivo de compras."""
        return os.path.join(
            projects_dir_for("entradas"), 
            f"COMPRAS_{self.project_name}.xlsx"
        )
    
    def _ensure_file_exists(self):
        """Crea el archivo de compras si no existe."""
        if not os.path.exists(self.compras_file):
            df = pd.DataFrame(columns=COMPRAS_HEADERS)
            write_excel_safe(df, self.compras_file, columns=COMPRAS_HEADERS)
    
    def generate_compras_from_entradas(self, entradas_file):
        """
        Genera resúmenes de compras desde el archivo de entradas detalladas.
        Agrupa por (FECHA, PROVEEDOR).
        
        Args:
            entradas_file (str): Ruta del archivo de entradas detalladas
            
        Returns:
            list: Lista de diccionarios con resúmenes de compras
        """
        df = read_excel_safe(entradas_file)
        
        if df.empty:
            return []
        
        # Asegurar que tenemos las columnas necesarias
        required_cols = ["FECHA", "PROVEEDOR", "PRECIO TOTAL"]
        
        for col in required_cols:
            if col not in df.columns:
                df[col] = ""
        
        # Convertir PRECIO TOTAL a numérico
        df["PRECIO TOTAL"] = pd.to_numeric(df["PRECIO TOTAL"], errors='coerce').fillna(0)
        
        # Agrupar por compra
        group_cols = ["FECHA", "PROVEEDOR"]
        
        compras = []
        
        for group_vals, group_df in df.groupby(group_cols, dropna=False):
            importe = group_df["PRECIO TOTAL"].sum()
            
            compra = {
                "FECHA": group_vals[0] if pd.notna(group_vals[0]) else "",
                "PROVEEDOR": group_vals[1] if pd.notna(group_vals[1]) else "",
                "IMPORTE": round(importe, 2)
            }
            
            compras.append(compra)
        
        return compras
    
    def append_compras(self, compras):
        """
        Agrega compras al archivo de compras.
        
        Args:
            compras (list): Lista de diccionarios con compras
            
        Returns:
            bool: True si se agregó correctamente
        """
        if not compras:
            return True
        
        try:
            # Leer compras existentes
            df_existing = read_excel_safe(self.compras_file)
            
            if df_existing.empty:
                df_existing = pd.DataFrame(columns=COMPRAS_HEADERS)
            
            # Crear DF con nuevas compras
            df_new = pd.DataFrame(compras, columns=COMPRAS_HEADERS)
            
            # Convertir columna IMPORTE a numérico
            df_new["IMPORTE"] = pd.to_numeric(df_new["IMPORTE"], errors='coerce').fillna(0)
            
            # Concatenar
            df_out = pd.concat([df_existing, df_new], ignore_index=True)
            
            # Guardar
            write_excel_safe(df_out, self.compras_file, columns=COMPRAS_HEADERS)
            
            return True
            
        except Exception as e:
            print(f"Error agregando compras: {e}")
            return False
    
    def get_compras_df(self):
        """
        Retorna el DataFrame de compras.
        
        Returns:
            pandas.DataFrame: DataFrame con las compras
        """
        df = read_excel_safe(self.compras_file)
        
        if df.empty:
            return pd.DataFrame(columns=COMPRAS_HEADERS)
        
        return df