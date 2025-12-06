"""
Punto de entrada principal de la aplicación.
Inicializa el sistema y lanza la interfaz gráfica.
"""

import sys
from PyQt5 import QtWidgets

from config.settings import initialize_system
from ui.main_window import MainWindow


def main():
    """
    Función principal: inicializa el sistema y lanza la aplicación.
    """
    # Inicializar directorios y archivos del sistema
    initialize_system()
    
    # Crear aplicación Qt
    app = QtWidgets.QApplication(sys.argv)
    
    # Crear y mostrar ventana principal
    window = MainWindow()
    window.show()
    
    # Ejecutar loop de la aplicación
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()