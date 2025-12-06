# Sistema de Gestión de Pedidos

Sistema profesional y modular para gestión de inventario, ventas y compras con tolerancia a errores ortográficos.

## 🚀 Características

- ✅ **Registro de Salidas y Entradas** con parseo inteligente de mensajes
- ✅ **Gestión de Stock** con recálculo automático
- ✅ **Tolerancia a errores** ortográficos en productos, unidades y claves
- ✅ **Fuzzy matching** para alias y unidades
- ✅ **Forma de Pago** con validación automática
- ✅ **Arquitectura modular** escalable y mantenible
- ✅ **Temas claro/oscuro**

## 📁 Estructura del Proyecto

```
pedidos_system/
├── config/
│   └── settings.py              # Configuración central
├── models/
│   ├── stock_manager.py         # Gestión de inventario
│   └── project_manager.py       # Gestión de proyectos
├── parsers/
│   └── message_parser.py        # Parseo de mensajes
├── utils/
│   ├── excel_utils.py           # Utilidades Excel
│   └── fuzzy_matching.py        # Fuzzy matching
├── ui/
│   ├── main_window.py           # Ventana principal
│   ├── tabs/
│   │   ├── registro_tab.py      # Tab de registro
│   │   └── stock_tab.py         # Tab de stock
│   ├── dialogs/
│   │   └── new_message_dialog.py
│   └── styles/
│       └── qss_styles.py        # Estilos Qt
├── main.py                      # Punto de entrada
├── requirements.txt
└── README.md
```

## 📦 Instalación

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. Estructura de carpetas (se crea automáticamente)

```
projects/
├── STOCK_MAESTRO.xlsx
├── PRODUCTOS_ALIASES.xlsx
├── PRODUCTOS_UNIDADES.xlsx
├── FORMAS_DE_PAGO.xlsx
├── salidas/
├── entradas/
└── backups_stock/
```

## 🎯 Uso

### Ejecutar la aplicación

```bash
python main.py
```

### Flujo de trabajo

1. **Configurar productos** (solo la primera vez):
   - Abre `STOCK_MAESTRO.xlsx` y agrega tus productos
   - Abre `PRODUCTOS_ALIASES.xlsx` y agrega alias
   - Abre `PRODUCTOS_UNIDADES.xlsx` y agrega unidades de medida
   - Abre `FORMAS_DE_PAGO.xlsx` y agrega formas de pago

2. **Crear proyecto** (ej. "MARZO_2025"):
   - Ve a la pestaña "Registro de Salidas" o "Registro de Entradas"
   - Haz clic en "Nuevo proyecto"
   - Ingresa el nombre del mes

3. **Insertar mensajes**:
   - Clic en "Insertar mensaje nuevo"
   - Pega el mensaje de WhatsApp o texto
   - Previsualiza y confirma

4. **Guardar**:
   - Haz clic en "Guardar filas"
   - El stock se actualiza automáticamente

5. **Recalcular stock** (si modificaste manualmente):
   - Ve a "Gestión de Stock"
   - Haz clic en "🔄 Recalcular Stock desde Movimientos"

## 📝 Formato de Mensajes

### Salidas (Ventas)

```
Vendedor: Juan Perez
Fecha: 01/03/2025
Cliente: ACME Corp
RUC: 12345678
Direccion: Lima
Forma de Pago: Contado

Producto: 10 Cajas vasos blancos
Precio Unitario: 80

Producto: 20 Millar brochetas bambu
Precio Unitario: 140
```

### Entradas (Compras)

```
Fecha: 01/03/2025
Proveedor: Proveedor S.A.
Forma de Pago: Credito 30 dias

Producto: 100 Cajas papel
Precio Unitario: 50
```

## 🔧 Tolerancia a Errores

El sistema reconoce automáticamente:

- ❌ `Vndedor` → ✅ `VENDEDOR`
- ❌ `Fcha` → ✅ `FECHA`
- ❌ `Prodcto` → ✅ `PRODUCTO`
- ❌ `CAJS` → ✅ `CAJAS`
- ❌ `Forma Pago ;` → ✅ `FORMA DE PAGO:`

## 🛠️ Archivos de Configuración

### STOCK_MAESTRO.xlsx

| ID_PRODUCTO | PRODUCTO_MAESTRO | UNIDAD_BASE | CANTIDAD_INICIAL | ENTRADAS | SALIDAS | STOCK_ACTUAL |
|-------------|------------------|-------------|------------------|----------|---------|--------------|
| P001        | Vasos Blancos    | CAJA        | 1000             | 200      | 150     | 1050         |

### PRODUCTOS_ALIASES.xlsx

| ALIAS          | ID_PRODUCTO |
|----------------|-------------|
| vasos blancos  | P001        |
| vaso blanco    | P001        |

### PRODUCTOS_UNIDADES.xlsx

| ID_PRODUCTO | UNIDAD_MENSAJE | FACTOR_A_BASE |
|-------------|----------------|---------------|
| P001        | CAJA           | 1             |
| P001        | PAQUETE        | 0.1           |

### FORMAS_DE_PAGO.xlsx

| FORMA_PAGO      |
|-----------------|
| Contado         |
| Credito 15 Dias |
| Credito 30 Dias |

## 🎨 Características de la Interfaz

- **Tema claro/oscuro**: Botón de cambio en la esquina superior derecha
- **Tablas con colores**: Stock bajo (naranja), stock negativo (rojo)
- **Previsualización**: Muestra los nombres y unidades oficiales antes de guardar
- **Validación en tiempo real**: Detecta errores antes de guardar

## 📊 Funciones Avanzadas

### Recálculo de Stock

Si modificas manualmente:
- `CANTIDAD_INICIAL` en `STOCK_MAESTRO.xlsx`
- Cantidades en archivos de salidas/entradas (por devoluciones)

Usa el botón **"🔄 Recalcular Stock desde Movimientos"** para sincronizar todo.

### Cierre de Periodo

Al finalizar el mes:
1. Ve a "Gestión de Stock"
2. Haz clic en "Cerrar Periodo"
3. Se crea un backup automático
4. `STOCK_ACTUAL` → `CANTIDAD_INICIAL`
5. `ENTRADAS` y `SALIDAS` se resetean a 0

## 🐛 Solución de Problemas

### Error: "Alias no reconocido"
- Agrega el alias en `PRODUCTOS_ALIASES.xlsx`
- O verifica la ortografía (el sistema tolera errores menores)

### Error: "Unidad no reconocida"
- Agrega la unidad en `PRODUCTOS_UNIDADES.xlsx`
- O verifica la ortografía (tolera plurales y errores menores)

### Stock no se actualiza
- Usa "Recalcular Stock desde Movimientos"
- Verifica que el producto tenga nombre maestro en `STOCK_MAESTRO.xlsx`

## 📞 Soporte

Para preguntas o problemas, revisa:
1. Los archivos de configuración están completos
2. Los nombres de productos coinciden entre archivos
3. Los factores de conversión son correctos

## 🔄 Próximas Funcionalidades (Entrega 2)

- 📊 Tabla de Ventas (resumen de salidas)
- 📊 Tabla de Compras (resumen de entradas)
- 💰 Sistema de Cobranza con arrastre de deudas
- 🔒 Cierre de Proyectos con archivado automático
- 📈 Reportes y estadísticas

## 📄 Licencia

Uso privado / empresarial.