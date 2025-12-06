"""
Parser de mensajes de entrada (Salidas/Entradas).
Extrae información estructurada de texto no estructurado.
"""

import re
import traceback
from datetime import datetime

from config.settings import KEYS_SALIDAS, KEYS_ENTRADAS
from utils.excel_utils import to_number
from utils.fuzzy_matching import fuzzy_match, normalize_separators


def split_lines(text):
    """
    Divide el texto en líneas, ignorando líneas vacías.
    
    Args:
        text (str): Texto a dividir
        
    Returns:
        list: Lista de líneas no vacías
    """
    lines = []
    
    # Primero intentar por saltos de línea
    for line in text.splitlines():
        l = line.strip()
        if l:
            lines.append(l)
    
    # Si no hay líneas, intentar por comas
    if not lines:
        for part in text.split(","):
            p = part.strip()
            if p:
                lines.append(p)
    
    return lines


def parse_kv_line(line, mode="salidas"):
    """
    Parsea una línea en formato clave:valor.
    Tolera errores ortográficos y de puntuación.
    
    Args:
        line (str): Línea a parsear
        mode (str): 'salidas' o 'entradas'
        
    Returns:
        tuple: (clave_normalizada, valor) o (None, None)
    """
    # Normalizar separadores (: ; .)
    line = normalize_separators(line)
    
    if ":" not in line:
        return (None, None)
    
    k, v = line.split(":", 1)
    k_raw = k.strip().upper()
    
    # Fuzzy matching de la clave
    keys_esperadas = KEYS_SALIDAS if mode == "salidas" else KEYS_ENTRADAS
    matched_key, _ = fuzzy_match(k_raw, keys_esperadas, threshold=0.70)
    
    # Normalizar algunas variantes
    if matched_key == "DIRECCION":
        matched_key = "DIRECCIÓN"
    elif matched_key == "FORMA PAGO":
        matched_key = "FORMA DE PAGO"
    
    return (matched_key, v.strip())


def try_extract_qty_unit_from_product_str(prod_str):
    """
    Intenta extraer cantidad y unidad del inicio del string de producto.
    Formato esperado: "10 Cajas producto X"
    
    Args:
        prod_str (str): String del producto
        
    Returns:
        tuple: (cantidad, unidad, resto_producto) o (None, None, prod_str)
    """
    s = prod_str.strip()
    
    # Regex: número (con decimales) + espacio + palabra (unidad) + resto
    m = re.match(r'^\s*([0-9]+(?:[\.,][0-9]+)?)\s+([A-Za-zÀÁÉÍÓÚàéíóúÑñ]+)\b\s*(.+)$', s)
    
    if m:
        cantidad = to_number(m.group(1)) or 0
        unidad = m.group(2).upper()
        resto = m.group(3).strip()
        return cantidad, unidad, resto
    
    return None, None, prod_str


def parse_message_generic(text, mode="salidas"):
    """
    Parsea un mensaje completo y extrae información estructurada.
    
    Args:
        text (str): Texto del mensaje
        mode (str): 'salidas' o 'entradas'
        
    Returns:
        list: Lista de diccionarios con los datos extraídos
    """
    try:
        lines = split_lines(text)
        if not lines:
            return []
        
        # Inicializar header según modo
        if mode == "salidas":
            header = {
                "VENDEDOR": "",
                "FECHA": "",
                "CLIENTE": "",
                "RUC": "",
                "DIRECCIÓN": "",
                "FORMA DE PAGO": ""
            }
        else:
            header = {
                "FECHA": "",
                "PROVEEDOR": "",
                "FORMA DE PAGO": ""
            }
        
        products = []
        i = 0
        n = len(lines)
        
        # Parsear header (hasta encontrar primer PRODUCTO)
        while i < n:
            k, v = parse_kv_line(lines[i], mode)
            
            # Si encontramos producto, salir del loop de header
            if k and k.startswith("PRODUCT"):
                break
            
            # Guardar valores de header
            if k:
                if k == "FECHA":
                    header["FECHA"] = v
                elif k == "VENDEDOR" and mode == "salidas":
                    header["VENDEDOR"] = v
                elif k == "CLIENTE" and mode == "salidas":
                    header["CLIENTE"] = v
                elif k == "RUC" and mode == "salidas":
                    header["RUC"] = v
                elif k == "DIRECCIÓN" and mode == "salidas":
                    header["DIRECCIÓN"] = v
                elif k == "PROVEEDOR" and mode == "entradas":
                    header["PROVEEDOR"] = v
                elif k == "FORMA DE PAGO":
                    header["FORMA DE PAGO"] = v
            
            i += 1
        
        # Si no hay fecha, usar hoy
        if not header.get("FECHA"):
            header["FECHA"] = datetime.now().strftime("%d/%m/%Y")
        
        # Parsear productos
        current = None
        
        while i < n:
            line = lines[i]
            k, v = parse_kv_line(line, mode)
            
            if k and k.startswith("PRODUCT"):
                # Guardar producto anterior si existe
                if current:
                    products.append(current)
                
                # Intentar extraer cantidad/unidad del valor
                qty, unit, rest = try_extract_qty_unit_from_product_str(v)
                
                current = {
                    "PRODUCTO": rest,
                    "CANTIDAD": qty,
                    "UNIDAD": unit,
                    "PRECIO UNITARIO": None
                }
                i += 1
                continue
            
            elif k == "CANTIDAD" and current is not None:
                current["CANTIDAD"] = to_number(v) or 0
                i += 1
                continue
            
            elif k == "UNIDAD" and current is not None:
                current["UNIDAD"] = v.upper()
                i += 1
                continue
            
            elif (k == "PRECIO UNITARIO" or k == "PRECIO") and current is not None:
                current["PRECIO UNITARIO"] = to_number(v) or 0.0
                i += 1
                continue
            
            else:
                # Si tenemos un producto sin cantidad, intentar extraer del nombre
                if current is not None and current.get("CANTIDAD") is None:
                    qty, unit, rest = try_extract_qty_unit_from_product_str(current["PRODUCTO"])
                    if qty is not None:
                        current["CANTIDAD"] = qty
                        if not current.get("UNIDAD"):
                            current["UNIDAD"] = unit
                        current["PRODUCTO"] = rest
                
                i += 1
                continue
        
        # Guardar último producto
        if current:
            products.append(current)
        
        # Construir filas finales
        rows = []
        for p in products:
            prod_name = (p.get("PRODUCTO") or "").strip()
            cantidad = p.get("CANTIDAD")
            unidad = p.get("UNIDAD")
            precio_unit = p.get("PRECIO UNITARIO")
            
            # Último intento de extraer cantidad/unidad del nombre
            if (cantidad is None or unidad is None) and prod_name:
                q, u, rest = try_extract_qty_unit_from_product_str(prod_name)
                if q is not None:
                    cantidad = cantidad or q
                    unidad = unidad or u
                    prod_name = rest
            
            cantidad = cantidad or 0
            unidad = (unidad or "").upper()
            precio_unit = precio_unit or 0.0
            precio_total = round(float(cantidad) * float(precio_unit), 2)
            
            # Construir fila según modo
            if mode == "salidas":
                row = {
                    "VENDEDOR": header.get("VENDEDOR", ""),
                    "FECHA": header.get("FECHA", ""),
                    "CLIENTE": header.get("CLIENTE", ""),
                    "RUC": header.get("RUC", ""),
                    "DIRECCIÓN": header.get("DIRECCIÓN", ""),
                    "PRODUCTO": prod_name,
                    "CANTIDAD": cantidad,
                    "UNIDAD": unidad,
                    "PRECIO UNITARIO": precio_unit,
                    "PRECIO TOTAL": precio_total,
                    "FORMA DE PAGO": header.get("FORMA DE PAGO", "")
                }
            else:
                row = {
                    "FECHA": header.get("FECHA", ""),
                    "PROVEEDOR": header.get("PROVEEDOR", ""),
                    "PRODUCTO": prod_name,
                    "CANTIDAD": cantidad,
                    "UNIDAD": unidad,
                    "PRECIO UNITARIO": precio_unit,
                    "PRECIO TOTAL": precio_total,
                    "FORMA DE PAGO": header.get("FORMA DE PAGO", "")
                }
            
            # Solo agregar si tiene producto
            if row.get("PRODUCTO"):
                rows.append(row)
        
        return rows
        
    except Exception:
        traceback.print_exc()
        return []