import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QTextEdit, QLabel, QGroupBox, QComboBox, QInputDialog
from PyQt6.QtCore import QTimer
import config

class DashboardTab(QWidget):
    def __init__(self, telethon_thread):
        super().__init__()
        self.thread = telethon_thread
        self.init_ui()
        
        # Автозапуск при старте приложения
        QTimer.singleShot(500, self.auto_start_existing_session)

    def init_ui(self):
        main_layout = QVBoxLayout()

        self.status_label = QLabel("ℹ️ Статус: Ожидание запуска...")
        self.status_label.setStyleSheet("font-weight: bold; color: #3b99fc; font-size: 13px; padding: 5px;")

        main_layout.addWidget(self.status_label)

        # --- БЛОК: Менеджер аккаунтов ---
        acc_group = QGroupBox("Менеджер аккаунтов")
        acc_layout = QVBoxLayout()

        select_layout = QHBoxLayout()
        select_layout.addWidget(QLabel("Выбрать аккаунт:"))
        self.acc_combo = QComboBox()
        self.refresh_account_list()
        select_layout.addWidget(self.acc_combo)
        
        self.btn_start_active = QPushButton("⚡ Запустить")
        self.btn_start_active.clicked.connect(self.start_selected_account)
        select_layout.addWidget(self.btn_start_active)
        acc_layout.addLayout(select_layout)

        new_acc_layout = QHBoxLayout()
        self.new_acc_name = QLineEdit()
        self.new_acc_name.setPlaceholderText("Имя нового аккаунта (например: back)")
        self.new_phone = QLineEdit()
        self.new_phone.setPlaceholderText("+79991234567")
        self.btn_add_acc = QPushButton("➕ Создать и авторизовать")
        self.btn_add_acc.clicked.connect(self.add_new_account)
        
        new_acc_layout.addWidget(self.new_acc_name)
        new_acc_layout.addWidget(self.new_phone)
        new_acc_layout.addWidget(self.btn_add_acc)
        acc_layout.addLayout(new_acc_layout)

        acc_group.setLayout(acc_group.layout() or acc_layout)

        # --- БЛОК: Консоль логов ---
        log_group = QGroupBox("Логи работы Core Engine")
        log_layout = QVBoxLayout()
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setStyleSheet("""
            background-color: #121212; 
            color: #00FF66; 
            font-family: 'Consolas', 'Courier New', monospace; 
            font-size: 12px;
            border: 1px solid #333333;
            border-radius: 4px;
        """)

        log_layout.addWidget(self.console)
        log_group.setLayout(log_layout)

        main_layout.addWidget(acc_group)
        main_layout.addWidget(log_group)
        self.setLayout(main_layout)

        # Привязываем сигналы запроса данных из потока к методам всплывающих окон
        self.thread.request_phone_signal.connect(self.show_phone_dialog)
        self.thread.request_code_signal.connect(self.show_code_dialog)
        self.thread.request_password_signal.connect(self.show_password_dialog)
        self.thread.auth_success.connect(self.on_auth_success)
        self.thread.profile_loaded.connect(self.show_profile)
        self.thread.request_self_profile_signal.connect(self.request_self_profile)

    def append_log(self, text):
        self.console.append(text)

    def refresh_account_list(self):
        self.acc_combo.clear()
        if os.path.exists(config.SESSIONS_DIR):
            sessions = [f[:-8] for f in os.listdir(config.SESSIONS_DIR) if f.endswith('.session')]
            if sessions:
                self.acc_combo.addItems(sessions)
            else:
                self.acc_combo.addItem("Нет созданных аккаунтов")

    def auto_start_existing_session(self):
        if self.acc_combo.count() > 0 and self.acc_combo.currentText() != "Нет созданных аккаунтов":
            session = self.acc_combo.currentText()
            self.status_label.setText(f"🤖 Статус: Автозапуск '{session}'...")
            self.thread.setup_account(session)
            self.thread.start()

    def start_selected_account(self):
        if self.thread.isRunning():
            self.thread.terminate()
            self.thread.wait()

        session = self.acc_combo.currentText()
        if session and session != "Нет созданных аккаунтов":
            self.status_label.setText(f"🤖 Статус: Переключение на '{session}'...")
            self.thread.setup_account(session)
            self.thread.start()

    def add_new_account(self):
        name = self.new_acc_name.text().strip()
        phone = self.new_phone.text().strip()
        
        if not name or not phone:
            self.console.append("❌ Ошибка: Для создания аккаунта введите имя и телефон!")
            return

        if self.thread.isRunning():
            self.thread.terminate()
            self.thread.wait()

        self.console.append(f"📝 Запуск сессии для нового аккаунта '{name}'...")
        self.thread.setup_account(name, phone)
        self.thread.start()
        
        self.new_acc_name.clear()
        self.new_phone.clear()

    # === ВСПЛЫВАЮЩИЕ ОКНА ДЛЯ ВВОДА ДАННЫХ ===
    def show_phone_dialog(self):
        phone, ok = QInputDialog.getText(self, "Вход в Telegram", "Введите номер телефона аккаунта:")
        if ok and phone.strip():
            self.thread.submit_phone(phone.strip())
        else:
            self.thread.terminate()

    def show_code_dialog(self):
        code, ok = QInputDialog.getText(self, "Вход в Telegram", "Введите код подтверждения из приложения/СМС:")
        if ok and code.strip():
            self.thread.submit_code(code.strip())
        else:
            self.thread.terminate()

    def show_password_dialog(self):
        password, ok = QInputDialog.getText(self, "Двухфакторная аутентификация", 
                                            "Введите ваш облачный пароль (2FA):", 
                                            QLineEdit.EchoMode.Password)
        if ok and password.strip():
            self.thread.submit_password(password.strip())
        else:
            self.thread.terminate()

    def on_auth_success(self):
        self.refresh_account_list()
        self.status_label.setText(f"🟢 Активен: {self.thread.session_name}")
