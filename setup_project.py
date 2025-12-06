"""
Script para crear la estructura de carpetas y archivos __init__.py
Ejecutar una sola vez después de crear los módulos.
"""

import os
import sys

# Estructura de carpetas
STRUCTURE = {
    "config": ["__init__.py"],
    "models": ["__init__.py"],
    "parsers": ["__init__.py"],
    "utils": ["__init__.py"],
    "ui": ["__init__.py"],
    "ui/tabs": ["__init__.py"],
    "ui/dialogs": ["__init__.py"],
    "ui/styles": ["__init__.py"],
}

def create_init_files():
    """Crea todos los archivos __init__.py necesarios."""
    created_count = 0
    existing_count = 0
    
    print("=" * 60)
    print("CONFIGURANDO ESTRUCTURA DEL PROYECTO")
    print("=" * 60)
    print()
    
    for folder, files in STRUCTURE.items():
        # Crear carpeta si no existe
        try:
            os.makedirs(folder, exist_ok=True)
            print(f"[OK] Carpeta: {folder}")
        except Exception as e:
            print(f"[ERROR] No se pudo crear carpeta {folder}: {e}")
            continue
        
        # Crear archivos __init__.py
        for file in files:
            filepath = os.path.join(folder, file)
            try:
                if not os.path.exists(filepath):
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write('"""Inicialización del módulo."""\n')
                    print(f"  [+] CREADO: {filepath}")
                    created_count += 1
                else:
                    print(f"  [-] Ya existe: {filepath}")
                    existing_count += 1
            except Exception as e:
                print(f"  [ERROR] No se pudo crear {filepath}: {e}")
    
    print()
    print("=" * 60)
    print(f"RESUMEN:")
    print(f"  - Archivos creados: {created_count}")
    print(f"  - Archivos existentes: {existing_count}")
    print("=" * 60)
    print()
    
    return created_count, existing_count

def verify_structure():
    """Verifica que los archivos principales existan."""
    print("VERIFICANDO ARCHIVOS PRINCIPALES...")
    print()
    
    required_files = [
        "main.py",
        "requirements.txt",
        "README.md"
    ]
    
    missing = []
    
    for file in required_files:
        if os.path.exists(file):
            print(f"  [OK] {file}")
        else:
            print(f"  [FALTA] {file}")
            missing.append(file)
    
    print()
    
    if missing:
        print("[ADVERTENCIA] Faltan archivos principales:")
        for f in missing:
            print(f"  - {f}")
        print()
    
    return len(missing) == 0

if __name__ == "__main__":
    print()
    print("INICIANDO CONFIGURACION...")
    print()
    
    try:
        # Crear estructura
        created, existing = create_init_files()
        
        # Verificar archivos principales
        all_ok = verify_structure()
        
        # Mensaje final
        if created > 0:
            print("[EXITO] Estructura creada exitosamente!")
        else:
            print("[INFO] Todos los archivos ya existian.")
        
        if not all_ok:
            print()
            print("[ADVERTENCIA] Faltan algunos archivos principales.")
            print("Asegurate de copiar todos los archivos .py a sus carpetas.")
        
        print()
        print("PROXIMOS PASOS:")
        print("  1. Copia todos los archivos .py a sus carpetas correspondientes")
        print("  2. Ejecuta: pip install -r requirements.txt")
        print("  3. Ejecuta: python main.py")
        print()
        
        input("Presiona ENTER para salir...")
        
    except Exception as e:
        print()
        print(f"[ERROR CRITICO] {e}")
        print()
        import traceback
        traceback.print_exc()
        print()
        input("Presiona ENTER para salir...")
        sys.exit(1)