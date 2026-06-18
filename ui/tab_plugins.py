import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QListWidget, QLabel, QHBoxLayout
import config

class PluginsTab(QWidget):
    def __init__(self, telethon_thread):
        super().__init__()
        self.thread = telethon_thread
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        layout.addWidget(QLabel("📋 Список доступных модулей автоматизации (папка /plugins):"))

        # Виджет списка файлов плагинов
        self.plugin_list = QListWidget()
        self.refresh_plugin_list()
        layout.addWidget(self.plugin_list)

        # Кнопки управления
        btn_layout = QHBoxLayout()
        self.btn_refresh_ui = QPushButton("🔄 Обновить список файлов")
        self.btn_refresh_ui.clicked.connect(self.refresh_plugin_list)
        
        self.btn_reload_core = QPushButton("🔌 Перезагрузить плагины в Telegram")
        self.btn_reload_core.setStyleSheet("background-color: #2b577a; color: white; font-weight: bold;")
        self.btn_reload_core.clicked.connect(self.reload_plugins_in_bot)

        btn_layout.addWidget(self.btn_refresh_ui)
        btn_layout.addWidget(self.btn_reload_core)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def refresh_plugin_list(self):
        self.plugin_list.clear()
        if os.path.exists(config.PLUGINS_DIR):
            files = [f for f in os.listdir(config.PLUGINS_DIR) if f.endswith('.py') and not f.startswith('__')]
            if files:
                self.plugin_list.addItems(files)
            else:
                self.plugin_list.addItem("Папка плагинов пуста")

    def reload_plugins_in_bot(self):
        self.thread.trigger_plugin_reload()
