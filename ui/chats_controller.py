import os
from PyQt6.QtWidgets import QListWidgetItem, QInputDialog, QLineEdit
from PyQt6.QtCore import Qt
import config
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QCheckBox, QPushButton


class ChatsController:
    def __init__(self, ui):
        self.ui = ui  # Ссылка на интерфейс ChatsTab, чтобы управлять его элементами
        self.thread = ui.thread  # Быстрый доступ к потоку Telethon
        
        # Подключаем сигналы бэкенда к методам отображения
        self.thread.chats_loaded.connect(self.ui.display_chats)
        self.thread.messages_loaded.connect(self.ui.display_messages)
        self.thread.profile_loaded.connect(self.ui.display_profile_info)
        self.thread.privacy_settings_loaded.connect(self.ui.display_privacy_settings)
        self.thread.active_sessions_loaded.connect(self.ui.display_active_sessions)
        # Подключаем сигналы динамической загрузки медиа
        # self.thread.media_loading_started.connect(self.on_media_loading_started)
        # self.thread.media_loading_finished.connect(self.on_media_loading_finished)
    

    def on_chat_selected(self, item):
        """Вызывается при клике на чат в списке"""
        self.ui.right_stack.setCurrentIndex(0)
        self.ui.current_chat_id = item.data(Qt.ItemDataRole.UserRole)
        
        # Активируем управление текстом
        self.ui.msg_input.setEnabled(True)
        self.ui.btn_send.setEnabled(True)
        self.ui.btn_attach.setEnabled(True)
        self.ui.msg_input.setFocus()

        # Вытаскиваем чистое имя чата
        full_text = item.text().replace("👤 ", "")
        raw_name = full_text.split('\n')
        clean_name = raw_name[0].strip()
        
        self.ui.chat_title.setText(clean_name)
        self.ui.messages_area.setText("🔄 Загрузка сообщений...")
        self.thread.trigger_messages_load(self.ui.current_chat_id)

    def send_message(self):
        """Отправка текстового сообщения"""
        text = self.ui.msg_input.text().strip()
        if text and self.ui.current_chat_id:
            self.thread.trigger_message_send(self.ui.current_chat_id, text)
            self.ui.msg_input.clear()

    def open_file_dialog(self):
        """Выбор и отправка файла в максимальном качестве"""
        from PyQt6.QtWidgets import QFileDialog
        if not self.ui.current_chat_id:
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self.ui, "Выберите оригинальный файл для отправки", "", "Все файлы (*)"
        )
        if file_path:
            self.thread.trigger_file_send(self.ui.current_chat_id, file_path)

    def on_media_clicked(self, url):
        """Клик по картинке в чате (скачивание 4K)"""
        try:
            url_str = url.toString()
            # Извлекаем только цифры, убирая префикс "msg_"
            message_id = int(url_str.replace("msg_", ""))
            
            if self.ui.current_chat_id and message_id:
                self.thread.trigger_max_download(self.ui.current_chat_id, message_id)

        except Exception as e:
            print(f"[UI ERROR]: {e}")

    def open_current_chat_profile(self):
        """Клик по названию чата в шапке"""
        if self.ui.current_chat_id:
            self.thread.trigger_profile_load(self.ui.current_chat_id)

    def open_settings_view(self):
        """Открытие меню настроек"""
        self.ui.right_stack.setCurrentIndex(1)
        self.ui.dashboard_tab.refresh_account_list()
        self.thread.trigger_privacy_load()
        self.thread.trigger_sessions_load()

    # --- ПЕРЕКЛЮЧАТЕЛИ ВЫПАДАЮЩИХ МЕНЮ ---
    def toggle_accounts_menu(self):
        if self.ui.dashboard_tab.isVisible():
            self.ui.dashboard_tab.hide()
            self.ui.btn_toggle_accounts.setText("🔑 Менеджер аккаунтов и сессий  ⚙️")
        else:
            self.ui.dashboard_tab.show()
            self.ui.btn_toggle_accounts.setText("🔑 Менеджер аккаунтов и сессий  ▲")

    def toggle_security_menu(self):
        if self.ui.security_container.isVisible():
            self.ui.security_container.hide()
            self.ui.btn_toggle_security.setText("🛡️ Безопасность и активные устройства  ⚙️")
        else:
            self.ui.security_container.show()
            self.ui.btn_toggle_security.setText("🛡️ Безопасность и активные устройства  ▲")

    def save_my_profile_data(self):
        """Сохранение био/имени"""
        first = self.ui.edit_first_name.text().strip()
        last = self.ui.edit_last_name.text().strip()
        about = self.ui.edit_about.text().strip()
        self.thread.trigger_profile_update(first, last, about)

    def open_proxy_dialog(self):
        """Открывает премиальное окно быстрой настройки Прокси с выбором протокола"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox
        import config
        
        dialog = QDialog(self.ui)
        dialog.setWindowTitle("🌐 Настройка подключения Прокси")
        dialog.resize(360, 360)
        dialog.setStyleSheet("background-color: #1a1a1a; color: white;")
        
        layout = QVBoxLayout(dialog)
        layout.setSpacing(6)
        
        # 1. Выпадающий список выбора типа Прокси
        layout.addWidget(QLabel("<b>Тип подключения:</b>"))
        type_combo = QComboBox()
        type_combo.addItems(["Без прокси", "SOCKS5", "MTProto"])
        type_combo.setStyleSheet("background-color: #262626; color: white; padding: 5px; border-radius: 4px;")
        
        # Выставляем текущий тип из конфига
        current_type = getattr(config, 'PROXY_TYPE', 'Без прокси')
        index = type_combo.findText(current_type)
        if index >= 0:
            type_combo.setCurrentIndex(index)
            
        layout.addWidget(type_combo)
        
        # Поля ввода данных (подтягиваем старые значения из config.py)
        ip_input = QLineEdit(config.PROXY_IP)
        ip_input.setPlaceholderText("IP адрес или хост серверов")
        ip_input.setStyleSheet("background-color: #262626; color: white; padding: 6px; border-radius: 4px; border: 1px solid #444;")
        
        port_input = QLineEdit(config.PROXY_PORT)
        port_input.setPlaceholderText("Порт (например: 1080 или 443)")
        port_input.setStyleSheet("background-color: #262626; color: white; padding: 6px; border-radius: 4px; border: 1px solid #444;")
        
        user_lbl = QLabel("<b>Пользователь (Username):</b>")
        user_input = QLineEdit(config.PROXY_USER)
        user_input.setPlaceholderText("Логин (если требуется)")
        user_input.setStyleSheet("background-color: #262626; color: white; padding: 6px; border-radius: 4px; border: 1px solid #444;")
        
        pass_lbl = QLabel("<b>Пароль (Password):</b>")
        pass_input = QLineEdit(config.PROXY_PASS)
        pass_input.setPlaceholderText("Пароль (если требуется)")
        pass_input.setStyleSheet("background-color: #262626; color: white; padding: 6px; border-radius: 4px; border: 1px solid #444;")

        # Динамическое изменение подсказок полей при переключении типа прокси
        def on_type_changed(text):
            if text == "Без прокси":
                ip_input.setEnabled(False)
                port_input.setEnabled(False)
                user_input.setEnabled(False)
                pass_input.setEnabled(False)
            elif text == "MTProto":
                ip_input.setEnabled(True)
                port_input.setEnabled(True)
                # Для MTProto юзернейм не нужен, а пароль становится SECRET-ключом
                user_lbl.hide()
                user_input.hide()
                pass_lbl.setText("<b>Секретный ключ (Secret):</b>")
                pass_input.setPlaceholderText("Секретный hex-ключ прокси")
                pass_input.setEchoMode(QLineEdit.EchoMode.Normal) # Показываем текст ключа
                pass_input.setEnabled(True)
            else: # SOCKS5
                ip_input.setEnabled(True)
                port_input.setEnabled(True)
                user_lbl.show()
                user_input.show()
                pass_lbl.setText("<b>Пароль (Password):</b>")
                pass_input.setPlaceholderText("Пароль (если требуется)")
                pass_input.setEchoMode(QLineEdit.EchoMode.Password) # Прячем пароль в звездочки
                pass_input.setEnabled(True)

        type_combo.currentTextChanged.connect(on_type_changed)
        on_type_changed(type_combo.currentText()) # Вызываем один раз при старте для настройки полей

        # Индикаторы
        lbl_status = QLabel("⚪ Статус: Ожидание проверки...")
        lbl_status.setStyleSheet("font-weight: bold; color: #aaa; margin-top: 5px;")
        lbl_ping = QLabel("⏳ Пинг: -- мс")
        lbl_ping.setStyleSheet("font-weight: bold; color: #888;")
        
        btn_save = QPushButton("⚡ Проверить и применить Прокси")
        btn_save.setStyleSheet("background-color: #2b577a; color: white; font-weight: bold; padding: 10px; border-radius: 6px;")
        
        def update_proxy_ui(success, status_text, ping_ms):
            lbl_status.setText("ℹ️ Статус: " + str(status_text))
            if success:
                lbl_status.setStyleSheet("font-weight: bold; color: #00FF66;")
                lbl_ping.setText("⚡ Пинг: " + str(ping_ms) + " мс")
                lbl_ping.setStyleSheet("font-weight: bold; color: #3b99fc;")
                btn_save.setEnabled(True)
                btn_save.setText("✅ Применено успешно")
            else:
                if "⏳" in status_text:
                    lbl_status.setStyleSheet("font-weight: bold; color: #ffcc00;")
                    lbl_ping.setText("⏳ Расчет пинга...")
                else:
                    lbl_status.setStyleSheet("font-weight: bold; color: #ff3333;")
                    lbl_ping.setText("❌ Связь отсутствует")
                    btn_save.setEnabled(True)
                    btn_save.setText("🔄 Повторить проверку")

        self.thread.proxy_status_signal.connect(update_proxy_ui)
        
        def save_proxy_action():
            p_type = type_combo.currentText()
            ip = ip_input.text().strip()
            port = port_input.text().strip()
            user = user_input.text().strip()
            password = pass_input.text().strip()
            
            btn_save.setEnabled(False)
            
            # 1. Применяем настройки в текущую оперативную память
            config.PROXY_TYPE = p_type
            config.PROXY_IP = ip
            config.PROXY_PORT = port
            config.PROXY_USER = user
            config.PROXY_PASS = password
            
            # 2. ФИЗИЧЕСКОЕ СОХРАНЕНИЕ: Перезаписываем config.py на диске
            try:
                config_path = os.path.join(config.BASE_DIR, 'config.py')
                
                # Читаем старые строки конфигурации
                with open(config_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # Перезаписываем только блок настроек прокси внизу файла
                with open(config_path, 'w', encoding='utf-8') as f:
                    for line in lines:
                        if line.startswith("PROXY_TYPE ="):
                            f.write(f'PROXY_TYPE = "{p_type}"\n')
                        elif line.startswith("PROXY_IP ="):
                            f.write(f'PROXY_IP = "{ip}"\n')
                        elif line.startswith("PROXY_PORT ="):
                            f.write(f'PROXY_PORT = "{port}"\n')
                        elif line.startswith("PROXY_USER ="):
                            f.write(f'PROXY_USER = "{user}"\n')
                        elif line.startswith("PROXY_PASS ="):
                            f.write(f'PROXY_PASS = "{password}"\n')
                        else:
                            f.write(line)
                            
                print(f"[PROXY]: Данные успешно сохранены в config.py!")
            except Exception as e:
                print(f"[PROXY ERROR]: Не удалось записать конфиг на диск: {e}")
            
            # Запускаем асинхронный пинг-тест в бэкенде
            self.thread.trigger_proxy_check(p_type, ip, port, user, password)

        
        btn_save.clicked.connect(save_proxy_action)

        
        # Добавляем все элементы в разметку
        layout.addWidget(QLabel("<b>Сервер IP:</b>"))
        layout.addWidget(ip_input)
        layout.addWidget(QLabel("<b>Порт:</b>"))
        layout.addWidget(port_input)
        layout.addWidget(user_lbl)
        layout.addWidget(user_input)
        layout.addWidget(pass_lbl)
        layout.addWidget(pass_input)
        layout.addWidget(lbl_status)
        layout.addWidget(lbl_ping)
        layout.addWidget(btn_save)
        
        dialog.exec()
        try: self.thread.proxy_status_signal.disconnect(update_proxy_ui)
        except: pass


    def open_dump_dialog(self, channel_id):
        """Открывает окно настроек экспорта с Прогресс-баром"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QCheckBox, QPushButton, QProgressBar
        from PyQt6.QtCore import Qt
        
        if not channel_id:
            if hasattr(self.ui, 'dashboard_tab'):
                self.ui.dashboard_tab.append_log("[LOG]: ❌ Сначала выберите чат для экспорта!")
            return

        dialog = QDialog(self.ui)
        dialog.setWindowTitle("HTML экспорт канала")
        dialog.resize(360, 440)
        dialog.setStyleSheet("background-color: #1a1a1a; color: white;")
        dialog.setWindowFlags(dialog.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)

        layout.addWidget(QLabel("<b>Лимит сообщений (0 - скачать всё):</b>"))
        limit_input = QLineEdit(dialog)
        limit_input.setText("100")
        limit_input.setStyleSheet("background-color: #262626; color: white; padding: 6px; border: 1px solid #333; border-radius: 4px;")
        layout.addWidget(limit_input)

        layout.addWidget(QLabel("<br><b>Что выгружать в архив:</b>"))
        check_photo = QCheckBox("Фотографии (Альбомы сеткой)", dialog)
        check_photo.setChecked(True)
        layout.addWidget(check_photo)

        check_video = QCheckBox("Video и кружочки", dialog)
        check_video.setChecked(True)
        layout.addWidget(check_video)

        check_text = QCheckBox("Текст сообщений", dialog)
        check_text.setChecked(True)
        layout.addWidget(check_text)

        # Текстовый статус над прогресс-баром
        status_label = QLabel("Ожидание запуска...", dialog)
        status_label.setStyleSheet("color: #a0a0a0; font-size: 12px;")
        layout.addWidget(status_label)

        # Создаем шкалу прогресса
        progress_bar = QProgressBar(dialog)
        progress_bar.setValue(0)
        progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #333;
                border-radius: 4px;
                text-align: center;
                background-color: #262626;
                color: white;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #00FF66;
                width: 10px;
            }
        """)
        layout.addWidget(progress_bar)

        btn_start = QPushButton("🚀 Запустить дамп", dialog)
        btn_start.setStyleSheet("background-color: #262626; color: #4caf50; padding: 10px; font-weight: bold; border-radius: 4px;")
        layout.addWidget(btn_start)

        # Сохраняем ссылки на элементы, чтобы управлять ими из функций
        dialog.status_label = status_label
        dialog.progress_bar = progress_bar
        dialog.btn_start = btn_start

        def on_start():
            try:
                limit = int(limit_input.text().strip())
            except ValueError:
                limit = 100

            allowed_types = []
            if check_photo.isChecked(): allowed_types.append("photo")
            if check_video.isChecked(): allowed_types.append("video")
            if check_text.isChecked(): allowed_types.append("text")

            # Блокируем кнопку, чтобы избежать повторных кликов
            btn_start.setEnabled(False)
            btn_start.setText("⏳ Выполняется экспорт...")
            status_label.setText("Передача задачи в поток Telethon...")

            if hasattr(self.ui, 'dashboard_tab'):
                self.ui.dashboard_tab.append_log(f"[LOG]: Запуск HTML-дампера для чата ID: {channel_id}...")
            
            # Запускаем, передавая сам объект окна dialog
            self.trigger_telethon_dump(channel_id, limit, allowed_types, dialog)

        btn_start.clicked.connect(on_start)
        dialog.exec()

    def trigger_telethon_dump(self, channel_id, limit, allowed_types, dialog):
        """Передает задачу в TelethonWorker и связывает шкалу прогресса"""
        import asyncio
        worker = self.ui.thread 
        
        if worker and hasattr(worker, 'client') and worker.client.is_connected():
            # Направляем текстовые логи в общую консоль
            if hasattr(self.ui, 'dashboard_tab'):
                worker.log_signal.connect(self.ui.dashboard_tab.append_log)

            # Выводим текущий лог прямо в текстовую метку окна
            worker.log_signal.connect(lambda text: dialog.status_label.setText(text))
            
            # Связываем сигнал процентов со шкалой прогресс-бара
            if hasattr(worker, 'progress_signal'):
                worker.progress_signal.connect(dialog.progress_bar.setValue)

            # Перехват финиша для изменения состояния кнопки в окне
            def on_dump_finished(text):
                if "🎉" in text:
                    dialog.btn_start.setEnabled(True)
                    dialog.btn_start.setText("✅ Закрыть окно")
                    dialog.btn_start.setStyleSheet("background-color: #262626; color: #00FF66; padding: 10px; font-weight: bold; border-radius: 4px;")
                    dialog.btn_start.clicked.disconnect()
                    dialog.btn_start.clicked.connect(dialog.accept)

            worker.log_signal.connect(on_dump_finished)

            # Безопасно запускаем корутину
            # Запускаем корутину в собывтном цикле потока TelethonWorker
            asyncio.run_coroutine_threadsafe(
                worker.export_chat_to_html(channel_id, limit, allowed_types),
                worker.loop
            )
        else:
            dialog.status_label.setText("❌ Ошибка: Сессия юзербота не активна!")
