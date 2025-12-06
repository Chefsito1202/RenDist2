"""
Configuración central del sistema de pedidos.
Contiene todas las rutas, nombres de archivos y constantes.
"""

import os

# ==================== DIRECTORIOS ====================
BASE_PROJECTS_DIR = "projects"
SUBDIR_SALIDAS = "salidas"
SUBDIR_ENTRADAS = "entradas"
SUBDIR_BACKUPS = "backups_stock"

# ==================== ARCHIVOS MAESTROS ====================
STOCK_FILE = os.path.join(BASE_PROJECTS_DIR, "STOCK_MAESTRO.xlsx")
ALIASES_FILE = os.path.join(BASE_PROJECTS_DIR, "PRODUCTOS_ALIASES.xlsx")
UNITS_FILE = os.path.join(BASE_PROJECTS_DIR, "PRODUCTOS_UNIDADES.xlsx")
FORMAS_PAGO_FILE = os.path.join(BASE_PROJECTS_DIR, "FORMAS_DE_PAGO.xlsx")

# ==================== HEADERS DE ARCHIVOS ====================
STOCK_HEADERS = [
    "ID_PRODUCTO", 
    "PRODUCTO_MAESTRO", 
    "UNIDAD_BASE", 
    "CANTIDAD_INICIAL", 
    "ENTRADAS", 
    "SALIDAS", 
    "STOCK_ACTUAL"
]

ALIASES_HEADERS = ["ALIAS", "ID_PRODUCTO"]
UNITS_HEADERS = ["ID_PRODUCTO", "UNIDAD_MENSAJE", "FACTOR_A_BASE"]
FORMAS_PAGO_HEADERS = ["FORMA_PAGO"]

HEADERS_SALIDAS = [
    "VENDEDOR",
    "FECHA",
    "CLIENTE",
    "RUC",
    "DIRECCIÓN",
    "PRODUCTO",
    "CANTIDAD",
    "UNIDAD",
    "PRECIO UNITARIO",
    "PRECIO TOTAL",
    "FORMA DE PAGO"
]

HEADERS_ENTRADAS = [
    "FECHA",
    "PROVEEDOR",
    "PRODUCTO",
    "CANTIDAD",
    "UNIDAD",
    "PRECIO UNITARIO",
    "PRECIO TOTAL",
    "FORMA DE PAGO"
]

# ==================== CLAVES PARA PARSEO ====================
KEYS_SALIDAS = [
    "VENDEDOR", 
    "FECHA", 
    "CLIENTE", 
    "RUC", 
    "DIRECCION", 
    "PRODUCTO", 
    "CANTIDAD", 
    "UNIDAD", 
    "PRECIO UNITARIO", 
    "PRECIO",
    "FORMA DE PAGO",
    "FORMA PAGO"
]

KEYS_ENTRADAS = [
    "FECHA", 
    "PROVEEDOR", 
    "PRODUCTO", 
    "CANTIDAD", 
    "UNIDAD", 
    "PRECIO UNITARIO", 
    "PRECIO",
    "FORMA DE PAGO",
    "FORMA PAGO"
]

# ==================== UMBRALES DE FUZZY MATCHING ====================
FUZZY_THRESHOLD_ALIAS = 0.80      # 80% para alias de productos
FUZZY_THRESHOLD_UNIT = 0.75       # 75% para unidades
FUZZY_THRESHOLD_KEY = 0.70        # 70% para claves de mensaje
FUZZY_THRESHOLD_MASTER = 0.85     # 85% para nombres maestros
FUZZY_THRESHOLD_FORMA_PAGO = 0.75 # 75% para formas de pago

# ==================== CONFIGURACIÓN DE UI ====================
APP_TITLE = "Pedidos - Sistema de Gestión"
APP_WIDTH = 1100
APP_HEIGHT = 720

# ==================== MENSAJES ====================
MSG_NO_PROJECT = "(ninguno)"
MSG_PROJECT_CREATED = "Proyecto creado:\n{}"
MSG_PROJECT_EXISTS = "El archivo ya existe:\n{}"
MSG_ROWS_SAVED = "{} filas guardadas en {} y actualizadas en STOCK_MAESTRO.xlsx."
MSG_STOCK_RECALCULATED = "Recálculo exitoso:\n• {} movimientos de entrada procesados\n• {} movimientos de salida procesados\n• Tiempo: {:.2f}s"

# ==================== FUNCIONES DE AYUDA ====================
def ensure_dir(path):
    """Crea un directorio si no existe."""
    if not os.path.exists(path):
        os.makedirs(path)

def projects_dir_for(mode):
    """Retorna el directorio de proyectos para salidas o entradas."""
    ensure_dir(BASE_PROJECTS_DIR)
    if mode == "salidas":
        p = os.path.join(BASE_PROJECTS_DIR, SUBDIR_SALIDAS)
    else:
        p = os.path.join(BASE_PROJECTS_DIR, SUBDIR_ENTRADAS)
    ensure_dir(p)
    return p

def ensure_master_files():
    """Crea los archivos maestros si no existen."""
    import pandas as pd
    
    try:
        if not os.path.exists(STOCK_FILE):
            pd.DataFrame(columns=STOCK_HEADERS).to_excel(STOCK_FILE, index=False)
        if not os.path.exists(ALIASES_FILE):
            pd.DataFrame(columns=ALIASES_HEADERS).to_excel(ALIASES_FILE, index=False)
        if not os.path.exists(UNITS_FILE):
            pd.DataFrame(columns=UNITS_HEADERS).to_excel(UNITS_FILE, index=False)
        if not os.path.exists(FORMAS_PAGO_FILE):
            pd.DataFrame(columns=FORMAS_PAGO_HEADERS).to_excel(FORMAS_PAGO_FILE, index=False)
    except Exception as e:
        print(f"Error creando archivos maestros: {e}")

def initialize_system():
    """Inicializa todos los directorios y archivos del sistema."""
    ensure_dir(BASE_PROJECTS_DIR)
    ensure_dir(os.path.join(BASE_PROJECTS_DIR, SUBDIR_SALIDAS))
    ensure_dir(os.path.join(BASE_PROJECTS_DIR, SUBDIR_ENTRADAS))
    ensure_dir(os.path.join(BASE_PROJECTS_DIR, SUBDIR_BACKUPS))
    ensure_master_files()