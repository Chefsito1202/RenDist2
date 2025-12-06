"""
Estilos QSS (Qt Style Sheets) para la interfaz.
Define temas claro y oscuro.
"""

LIGHT_THEME = """
    QMainWindow { 
        background-color: #f4f6f9; 
    }
    
    QWidget { 
        font-family: 'Segoe UI', Arial; 
        font-size: 13px; 
        color: #333; 
    }
    
    QPushButton { 
        background: #007bff;
        color: white; 
        border-radius: 8px; 
        padding: 10px 15px; 
        border: none;
    }
    QPushButton:hover { 
        background: #0056b3;
    }
    QPushButton:pressed { 
        background: #003d80;
    }
    QPushButton:disabled { 
        background: #a9c5e5; 
        color: #eee; 
    }
    
    QComboBox, QLineEdit, QTextEdit { 
        background: white; 
        border: 1px solid #ced4da; 
        border-radius: 6px; 
        padding: 8px; 
    }
    
    QLabel { 
        color: #1e2f41; 
        font-weight: 600; 
    }
    
    QTableWidget { 
        background: white; 
        border: 1px solid #dee2e6; 
        gridline-color: #dee2e6; 
        border-radius: 8px;
        padding: 2px;
    }
    
    QHeaderView::section { 
        background-color: #e9ecef;
        color: #333;
        padding: 8px; 
        border: 1px solid #dee2e6; 
        font-weight: bold;
    }
    
    QTabWidget::pane { 
        border-top: 1px solid #ced4da; 
    }
    
    QTabBar::tab { 
        background: #e9ecef; 
        color: #495057;
        padding: 10px 15px; 
        border-top-left-radius: 6px; 
        border-top-right-radius: 6px; 
        margin-right: 2px;
    }
    
    QTabBar::tab:selected { 
        background: #f4f6f9; 
        color: #007bff;
        border-bottom: 2px solid #007bff; 
    }
    
    QStatusBar { 
        background-color: #e9ecef; 
        border-top: 1px solid #dee2e6; 
        padding: 5px; 
    }
"""

DARK_THEME = """
    QMainWindow { 
        background-color: #1a202c; 
    }
    
    QWidget { 
        font-family: 'Segoe UI', Arial; 
        font-size: 13px; 
        color: #e2e8f0; 
    }

    QPushButton { 
        background: #4299e1;
        color: white; 
        border-radius: 8px; 
        padding: 10px 15px; 
        border: none;
    }
    QPushButton:hover { 
        background: #3182ce;
    }
    QPushButton:pressed { 
        background: #2b6cb0;
    }
    QPushButton:disabled { 
        background: #718096; 
        color: #ccc; 
    }

    QComboBox, QLineEdit, QTextEdit { 
        background: #2d3748; 
        border: 1px solid #4a5568; 
        border-radius: 6px; 
        padding: 8px; 
        color: #e2e8f0; 
    }

    QLabel { 
        color: #e2e8f0; 
        font-weight: 600; 
    }

    QTableWidget { 
        background: #2d3748; 
        alternate-background-color: #242c38;
        color: #e2e8f0; 
        border: 1px solid #4a5568; 
        gridline-color: #4a5568; 
        border-radius: 8px;
        padding: 2px;
    }
    
    QHeaderView::section { 
        background-color: #1a202c; 
        color: #e2e8f0;
        padding: 8px; 
        border: 1px solid #4a5568; 
        font-weight: bold;
    }

    QTabWidget::pane { 
        border-top: 1px solid #4a5568; 
    }
    
    QTabBar::tab { 
        background: #2d3748; 
        color: #a0aec0;
        padding: 10px 15px; 
        border-top-left-radius: 6px; 
        border-top-right-radius: 6px; 
        margin-right: 2px;
    }
    
    QTabBar::tab:selected { 
        background: #1a202c; 
        color: #4299e1;
        border-bottom: 2px solid #4299e1; 
    }
    
    QStatusBar { 
        background-color: #2d3748; 
        border-top: 1px solid #4a5568; 
        padding: 5px; 
    }
"""

BANNER_LIGHT = "font-size:20px; font-weight:700; color:#007bff; padding:8px; margin-left: 5px;"
BANNER_DARK = "font-size:20px; font-weight:700; color:#4299e1; padding:8px; margin-left: 5px;"