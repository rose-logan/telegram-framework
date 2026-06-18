from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget
from ui.tab_chats import ChatsTab
from core.client_manager import TelethonWorker

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Core Engine Premium")
        self.resize(1150, 750)

        # Единый поток Telethon
        self.telethon_thread = TelethonWorker()

        # Главный и единственный экран чатов (все настройки теперь внутри него)
        self.chats_tab = ChatsTab(self.telethon_thread)
        self.setCentralWidget(self.chats_tab)

        # Запуск фонового логгера
        self.telethon_thread.log_signal.connect(lambda text: print(f"[LOG]: {text}"))
