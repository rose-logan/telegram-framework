import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    # Наш собственный, независимый темный дизайн
    custom_dark_style = """
        QMainWindow {
            background-color: #1a1a1a;
        }
        QTabWidget::pane {
            border: 1px solid #333333;
            background-color: #1a1a1a;
        }
        QTabBar::tab {
            background-color: #262626;
            color: #b3b3b3;
            padding: 8px 20px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background-color: #333333;
            color: #3b99fc;
            font-weight: bold;
        }
        QGroupBox {
            color: #3b99fc;
            font-weight: bold;
            border: 1px solid #333333;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 12px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QLineEdit {
            background-color: #262626;
            color: #ffffff;
            border: 1px solid #444444;
            border-radius: 4px;
            padding: 6px;
        }
        QLineEdit:focus {
            border: 1px solid #3b99fc;
        }
        QComboBox {
            background-color: #262626;
            color: #ffffff;
            border: 1px solid #444444;
            border-radius: 4px;
            padding: 5px;
        }
        QPushButton {
            background-color: #2b2b2b;
            color: #ffffff;
            border: 1px solid #444444;
            border-radius: 4px;
            padding: 6px 15px;
        }
        QPushButton:hover {
            background-color: #3b99fc;
            color: #ffffff;
        }
        QPushButton:pressed {
            background-color: #1c7cd6;
        }
        QListWidget {
            background-color: #262626;
            color: #ffffff;
            border: 1px solid #333333;
            border-radius: 4px;
        }
        QLabel {
            color: #e0e0e0;
        }
        QTabBar::tab {
            background-color: #262626;
            color: #b3b3b3;
            padding: 15px 10px;
            border-bottom: 1px solid #333333;
            text-align: left;
            min-width: 100px;
        }

    """
    
    app.setStyleSheet(custom_dark_style)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
