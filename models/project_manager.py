"""
Gestor de Proyectos - Maneja creación, listado y operaciones con proyectos.
Un proyecto es un periodo de trabajo (típicamente un mes).
"""

import os
import pandas as pd

from config.settings import (
    projects_dir_for,
    HEADERS_SALIDAS,
    HEADERS_ENTRADAS
)
from utils.excel_utils import (
    list_excel_files,
    create_excel_if_not_exists,
    append_rows_to_excel,
    open_file_with_default_app
)


class ProjectManager:
    """
    Gestor de proyectos (archivos Excel por periodo/mes).
    """
    
    def __init__(self):
        pass
    
    def list_projects(self, mode):
        """
        Lista todos los proyectos disponibles para un modo.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            
        Returns:
            list: Lista de nombres de archivos .xlsx
        """
        directory = projects_dir_for(mode)
        return list_excel_files(directory)
    
    def create_project(self, mode, name):
        """
        Crea un nuevo proyecto (archivo Excel).
        
        Args:
            mode (str): 'salidas' o 'entradas'
            name (str): Nombre del proyecto (ej. 'MARZO_2025')
            
        Returns:
            tuple: (success: bool, filepath: str)
        """
        if not name.strip():
            return False, ""
        
        # Asegurar extensión .xlsx
        if not name.lower().endswith(".xlsx"):
            name = name + ".xlsx"
        
        path = os.path.join(projects_dir_for(mode), name)
        
        # Verificar si ya existe
        if os.path.exists(path):
            return False, path
        
        # Crear archivo con headers apropiados
        headers = HEADERS_SALIDAS if mode == "salidas" else HEADERS_ENTRADAS
        success = create_excel_if_not_exists(path, headers)
        
        return success, path
    
    def append_rows(self, mode, project_filename, rows):
        """
        Agrega filas a un proyecto existente.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            project_filename (str): Nombre del archivo del proyecto
            rows (list): Lista de diccionarios con las filas
            
        Returns:
            bool: True si se agregó correctamente
        """
        path = os.path.join(projects_dir_for(mode), project_filename)
        headers = HEADERS_SALIDAS if mode == "salidas" else HEADERS_ENTRADAS
        
        return append_rows_to_excel(path, rows, headers)
    
    def open_project(self, mode, project_filename):
        """
        Abre un proyecto con la aplicación predeterminada del sistema.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            project_filename (str): Nombre del archivo
            
        Returns:
            bool: True si se abrió correctamente
        """
        path = os.path.join(projects_dir_for(mode), project_filename)
        return open_file_with_default_app(path)
    
    def open_projects_folder(self, mode):
        """
        Abre la carpeta de proyectos en el explorador de archivos.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            
        Returns:
            bool: True si se abrió correctamente
        """
        path = os.path.abspath(projects_dir_for(mode))
        return open_file_with_default_app(path)
    
    def get_project_path(self, mode, project_filename):
        """
        Obtiene la ruta completa de un proyecto.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            project_filename (str): Nombre del archivo
            
        Returns:
            str: Ruta completa del archivo
        """
        return os.path.join(projects_dir_for(mode), project_filename)
    
    def project_exists(self, mode, project_filename):
        """
        Verifica si un proyecto existe.
        
        Args:
            mode (str): 'salidas' o 'entradas'
            project_filename (str): Nombre del archivo
            
        Returns:
            bool: True si existe
        """
        path = self.get_project_path(mode, project_filename)
        return os.path.exists(path)