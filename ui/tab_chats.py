import os
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem, QTextBrowser, QLabel, QSplitter, QPushButton, QStackedWidget, QLineEdit, QGroupBox
from PyQt6.QtCore import Qt
import config
from ui.tab_dashboard import DashboardTab
from ui.chats_controller import ChatsController
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QImage

class ChatsTab(QWidget):
    def __init__(self, telethon_thread):
        super().__init__()
        self.thread = telethon_thread
        self.current_chat_id = None
        self.controller = ChatsController(self)
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #262626; }")

        # Левая панель
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        search_bar = QLabel("  💬 Диалоги")
        search_bar.setFixedHeight(50)
        search_bar.setStyleSheet("font-size: 15px; font-weight: bold; color: #3b99fc; background-color: #1a1a1a; border-bottom: 1px solid #262626;")
        left_layout.addWidget(search_bar)

        self.chats_list = QListWidget()
        self.chats_list.setStyleSheet("QListWidget { background-color: #1a1a1a; border: none; } QListWidget::item { padding: 12px 15px; border-bottom: 1px solid #222; } QListWidget::item:hover { background-color: #262626; } QListWidget::item:selected { background-color: #2b577a; color: white; }")
        self.chats_list.itemClicked.connect(self.controller.on_chat_selected)
        left_layout.addWidget(self.chats_list)

        # Нижняя панель под чатами: Обновить и Быстрый Прокси
        bottom_menu = QHBoxLayout()
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setFixedHeight(40)
        self.btn_refresh.setStyleSheet("background-color: #1a1a1a; border: none; border-top: 1px solid #262626; color: #888;")
        self.btn_refresh.clicked.connect(self.thread.trigger_chats_refresh)
        
        # Переносим кнопку Прокси сюда в виде компактной иконки глобуса
        self.btn_fast_proxy = QPushButton("🌐 Прокси")
        self.btn_fast_proxy.setFixedHeight(40)
        self.btn_fast_proxy.setStyleSheet("background-color: #1a1a1a; border: none; border-top: 1px solid #262626; color: #3b99fc; font-weight: bold;")
        # Подключаем вызов всплывающего окна из контроллера
        self.btn_fast_proxy.clicked.connect(self.controller.open_proxy_dialog)

        bottom_menu.addWidget(self.btn_refresh)
        bottom_menu.addWidget(self.btn_fast_proxy)
        left_layout.addLayout(bottom_menu)

        # Правая панель
        self.right_stack = QStackedWidget()
        self.setup_chat_view()       # Вызов сборки чата
        self.setup_settings_view()   # Вызов сборки настроек
        self.setup_profile_view()    # Вызов сборки профиля

        splitter.addWidget(left_widget)
        splitter.addWidget(self.right_stack)
        splitter.setSizes([320, 830])
        layout.addWidget(splitter)
        self.setLayout(layout)

    def setup_chat_view(self):
        """Собираем экран переписки (Экран 1)"""
        self.chat_view_widget = QWidget()
        chat_layout = QVBoxLayout(self.chat_view_widget)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        top_bar = QWidget()
        top_bar.setFixedHeight(50)
        top_bar.setStyleSheet("background-color: #1a1a1a; border-bottom: 1px solid #262626;")
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(15, 0, 15, 0)

        self.chat_title = QPushButton("Выберите диалог...")
        self.chat_title.setStyleSheet("QPushButton { font-size: 14px; font-weight: bold; color: #ffffff; border: none; background: transparent; text-align: left; } QPushButton:hover { color: #3b99fc; }")
        self.chat_title.clicked.connect(self.controller.open_current_chat_profile)
        
        self.btn_settings = QPushButton("⚙️ Настройки софта")
        self.btn_settings.setStyleSheet("background-color: #262626; padding: 5px 12px; border-radius: 4px;")
        self.btn_settings.clicked.connect(self.controller.open_settings_view)
                # Кнопка HTML-Экспорта канала в шапке чата
        self.btn_export = QPushButton("📥 Экспорт", top_bar)
        self.btn_export.setStyleSheet("""
            QPushButton {
                background-color: #262626; 
                padding: 5px 12px; 
                border-radius: 4px; 
                font-weight: bold; 
                color: #2481cc;
                border: none;
            }
            QPushButton:hover {
                background-color: #333333;
                color: #4caf50;
            }
        """)
        
        # При клике открываем модальное окно настроек из контроллера
        # self.current_chat_id — замените на имя вашей переменной текущего чата в ChatsTab
        self.btn_export.clicked.connect(lambda: self.controller.open_dump_dialog(self.current_chat_id))


        tb_layout.addWidget(self.chat_title)
        tb_layout.addStretch()
        tb_layout.addWidget(self.btn_export)
        tb_layout.addWidget(self.btn_settings)
        chat_layout.addWidget(top_bar)

        self.messages_area = QTextBrowser()
        self.messages_area.setReadOnly(True)
        self.messages_area.setOpenLinks(False)
        self.messages_area.anchorClicked.connect(self.controller.on_media_clicked)
        self.apply_background_theme()
        chat_layout.addWidget(self.messages_area)

        self.input_panel = QWidget()
        self.input_panel.setStyleSheet("background-color: #1a1a1a; border-top: 1px solid #262626;")
        inp_layout = QHBoxLayout(self.input_panel)
        inp_layout.setContentsMargins(15, 10, 15, 10)

        self.btn_attach = QPushButton("📎")
        self.btn_attach.setFixedSize(36, 36)
        self.btn_attach.setStyleSheet("QPushButton { background-color: #262626; border: 1px solid #444; border-radius: 18px; font-size: 14px; color: white; } QPushButton:hover { background-color: #3b99fc; border-color: #3b99fc; }")
        self.btn_attach.clicked.connect(self.controller.open_file_dialog)
        self.btn_attach.setEnabled(False)

        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("Напишите сообщение...")
        self.msg_input.setStyleSheet("background-color: #262626; border: 1px solid #444; padding: 8px; border-radius: 6px; color: white;")
        self.msg_input.returnPressed.connect(self.controller.send_message)
        self.msg_input.setEnabled(False)

        self.btn_send = QPushButton("➡️")
        self.btn_send.setFixedSize(36, 36)
        self.btn_send.setStyleSheet("background-color: #2b577a; color: white; font-weight: bold; border-radius: 18px; font-size: 14px;")
        self.btn_send.clicked.connect(self.controller.send_message)
        self.btn_send.setEnabled(False)

        inp_layout.addWidget(self.btn_attach)
        inp_layout.addWidget(self.msg_input)
        inp_layout.addWidget(self.btn_send)
        chat_layout.addWidget(self.input_panel)
        self.right_stack.addWidget(self.chat_view_widget)
    def setup_settings_view(self):
        """Собираем экран настроек с кнопками меню (Экран 2)"""
        self.settings_view_widget = QWidget()
        set_layout = QVBoxLayout(self.settings_view_widget)
        set_layout.setContentsMargins(20, 20, 20, 20)
        set_layout.setSpacing(10)
        
        self.dashboard_tab = DashboardTab(self.thread)
        
        btn_close_settings = QPushButton("⬅️ Вернуться к диалогам")
        btn_close_settings.setStyleSheet("background-color: #2b577a; font-weight: bold; padding: 12px; border-radius: 6px;")
        btn_close_settings.clicked.connect(lambda: self.right_stack.setCurrentIndex(0))
        set_layout.addWidget(btn_close_settings)
        
        btn_my_profile = QPushButton("👤 Настройки моего профиля (Имя, Bio)")
        btn_my_profile.setStyleSheet("background-color: #1a1a1a; border: 1px solid #333; padding: 12px; border-radius: 6px; text-align: left; padding-left: 15px; color: #3b99fc;")
        btn_my_profile.clicked.connect(lambda: self.thread.trigger_profile_load(None))
        set_layout.addWidget(btn_my_profile)

        self.btn_toggle_accounts = QPushButton("🔑 Менеджер аккаунтов и сессий  ⚙️")
        self.btn_toggle_accounts.setStyleSheet("background-color: #1a1a1a; border: 1px solid #333; padding: 12px; border-radius: 6px; text-align: left; padding-left: 15px;")
        self.btn_toggle_accounts.clicked.connect(self.controller.toggle_accounts_menu)
        set_layout.addWidget(self.btn_toggle_accounts)

        self.dashboard_tab.hide()
        set_layout.addWidget(self.dashboard_tab)

        self.btn_toggle_security = QPushButton("🛡️ Безопасность и активные устройства  ⚙️")
        self.btn_toggle_security.setStyleSheet("background-color: #1a1a1a; border: 1px solid #333; padding: 12px; border-radius: 6px; text-align: left; padding-left: 15px;")
        self.btn_toggle_security.clicked.connect(self.controller.toggle_security_menu)
        set_layout.addWidget(self.btn_toggle_security)

        self.security_container = QWidget()
        sec_vbox = QVBoxLayout(self.security_container)
        sec_vbox.setContentsMargins(0, 5, 0, 5)

        privacy_group = QGroupBox("Конфиденциальность в Telegram")
        pr_vbox = QVBoxLayout(privacy_group)
        self.lbl_privacy_online = QLabel("Кто видит статус 'В сети': Загрузка...")
        self.lbl_privacy_phone = QLabel("Кто видит номер телефона: Загрузка...")
        self.lbl_privacy_calls = QLabel("Кто может мне звонить: Загрузка...")
        pr_vbox.addWidget(self.lbl_privacy_online)
        pr_vbox.addWidget(self.lbl_privacy_phone)
        pr_vbox.addWidget(self.lbl_privacy_calls)
        sec_vbox.addWidget(privacy_group)

        sessions_group = QGroupBox("Активные устройства")
        sess_vbox = QVBoxLayout(sessions_group)
        self.sessions_list_widget = QListWidget()
        self.sessions_list_widget.setStyleSheet("background-color: #121212; border: 1px solid #262626; padding: 5px;")
        self.sessions_list_widget.setFixedHeight(100)
        sess_vbox.addWidget(self.sessions_list_widget)
        
        btn_terminate_all = QPushButton("🔒 Завершить ВСЕ другие сессии")
        btn_terminate_all.setStyleSheet("background-color: #cc3333; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        btn_terminate_all.clicked.connect(self.thread.trigger_sessions_reset)
        sess_vbox.addWidget(btn_terminate_all)
        sec_vbox.addWidget(sessions_group)

        self.security_container.hide()
        set_layout.addWidget(self.security_container)

        self.btn_toggle_proxy = QPushButton("🌐 Настройки подключения Прокси (Proxy)  ⚙️")
        self.btn_toggle_proxy.setStyleSheet("background-color: #1a1a1a; border: 1px solid #333; padding: 12px; border-radius: 6px; text-align: left; padding-left: 15px;")
        self.btn_toggle_proxy.clicked.connect(self.controller.open_proxy_dialog)
        set_layout.addWidget(self.btn_toggle_proxy)

        self.proxy_container = QWidget()
        prx_vbox = QVBoxLayout(self.proxy_container)
        prx_vbox.setContentsMargins(0, 5, 0, 5)

        proxy_group = QGroupBox("Параметры SOCKS5 / MTProto")
        prx_fields = QVBoxLayout(proxy_group)
        self.proxy_ip = QLineEdit()
        self.proxy_ip.setPlaceholderText("IP адрес (например: 192.168.1.1)")
        self.proxy_port = QLineEdit()
        self.proxy_port.setPlaceholderText("Порт (например: 1080)")
        self.proxy_user = QLineEdit()
        self.proxy_user.setPlaceholderText("Логин (если требуется)")
        self.proxy_pass = QLineEdit()
        self.proxy_pass.setPlaceholderText("Пароль (если требуется)")
        self.proxy_pass.setEchoMode(QLineEdit.EchoMode.Password)

        btn_save_proxy = QPushButton("💾 Применить и сохранить Прокси")
        btn_save_proxy.setStyleSheet("background-color: #2b577a; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        
        prx_fields.addWidget(QLabel("Сервер IP:"))
        prx_fields.addWidget(self.proxy_ip)
        prx_fields.addWidget(QLabel("Порт:"))
        prx_fields.addWidget(self.proxy_port)
        prx_fields.addWidget(QLabel("Пользователь (Username):"))
        prx_fields.addWidget(self.proxy_user)
        prx_fields.addWidget(QLabel("Пароль (Password):"))
        prx_fields.addWidget(self.proxy_pass)
        prx_fields.addWidget(btn_save_proxy)
        prx_vbox.addWidget(proxy_group)

        self.proxy_container.hide()
        set_layout.addWidget(self.proxy_container)
        
        set_layout.addStretch()
        self.right_stack.addWidget(self.settings_view_widget)
    def setup_profile_view(self):
        """Собираем экран личного профиля (Экран 3)"""
        self.profile_view_widget = QWidget()
        prof_layout = QVBoxLayout(self.profile_view_widget)
        prof_layout.setContentsMargins(20, 20, 20, 20)

        btn_close_profile = QPushButton("⬅️ Назад к переписке")
        btn_close_profile.setStyleSheet("background-color: #2b577a; font-weight: bold; padding: 10px;")
        btn_close_profile.clicked.connect(lambda: self.right_stack.setCurrentIndex(0))
        prof_layout.addWidget(btn_close_profile)

        self.info_group = QGroupBox("Информация о пользователе / чате")
        inf_vbox = QVBoxLayout(self.info_group)
        self.lbl_prof_name = QLabel("Имя: ...")
        self.lbl_prof_username = QLabel("Юзернейм: ...")
        self.lbl_prof_phone = QLabel("Телефон: ...")
        self.lbl_prof_about = QLabel("О себе / Описание: ...")
        self.lbl_prof_about.setWordWrap(True)
        inf_vbox.addWidget(self.lbl_prof_name)
        inf_vbox.addWidget(self.lbl_prof_username)
        inf_vbox.addWidget(self.lbl_prof_phone)
        inf_vbox.addWidget(self.lbl_prof_about)
        prof_layout.addWidget(self.info_group)

        self.edit_group = QGroupBox("📝 Редактировать мой профиль")
        ed_vbox = QVBoxLayout(self.edit_group)
        self.edit_first_name = QLineEdit()
        self.edit_first_name.setPlaceholderText("Имя")
        self.edit_last_name = QLineEdit()
        self.edit_last_name.setPlaceholderText("Фамилия")
        self.edit_about = QLineEdit()
        self.edit_about.setPlaceholderText("О себе (био)")
        btn_save_profile = QPushButton("💾 Сохранить изменения в Telegram")
        btn_save_profile.setStyleSheet("background-color: #00FF66; color: black; font-weight: bold; padding: 8px;")
        btn_save_profile.clicked.connect(self.controller.save_my_profile_data)

        ed_vbox.addWidget(QLabel("Имя:"))
        ed_vbox.addWidget(self.edit_first_name)
        ed_vbox.addWidget(QLabel("Фамилия:"))
        ed_vbox.addWidget(self.edit_last_name)
        ed_vbox.addWidget(QLabel("О себе:"))
        ed_vbox.addWidget(self.edit_about)
        ed_vbox.addWidget(btn_save_profile)
        prof_layout.addWidget(self.edit_group)
        
        prof_layout.addStretch()
        self.right_stack.addWidget(self.profile_view_widget)

    def apply_background_theme(self):
        """Отрисовка фоновых обоев чата"""
        bg_style = "QTextBrowser { background-color: #0e0e0e; color: #ffffff; border: none; padding-top: 15px; padding-bottom: 15px; padding-left: 35px; padding-right: 35px; font-size: 13px;"
        if os.path.exists(config.THEMES_DIR):
            images = [f for f in os.listdir(config.THEMES_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if images:
                img_path = os.path.join(config.THEMES_DIR, images[0]).replace("\\", "/")
                bg_style += f"background-image: url('{img_path}'); background-position: center; background-repeat: no-repeat; background-attachment: fixed;"
        bg_style += "}"
        self.messages_area.setStyleSheet(bg_style)

    def display_chats(self, chats):
        """Отображение диалогов в левой панели"""
        self.chats_list.clear()
        if not chats:
            self.chats_list.addItem("Нет активных диалогов")
            return
        for chat_id, name, last_msg in chats:
            item = QListWidgetItem()
            safe_name = name if name else "Без имени"
            item.setText(f"👤 {safe_name}\n   {last_msg}")
            item.setData(Qt.ItemDataRole.UserRole, chat_id)
            self.chats_list.addItem(item)

    def display_messages(self, messages):
        """Отрисовка премиальных баблов переписки"""
        self.messages_area.clear()
        doc = self.messages_area.document()
        for _, _, _, file_path, _ in messages:
            if file_path and os.path.exists(file_path):
                # Определяем тип media по расширению
                ext = os.path.splitext(file_path)[1].lower()
                if ext in {'.mp4', '.webm', '.ogg'}:
                    # Для видео Qt не требует предварительной загрузки ресурса, просто используем путь
                    continue
                # Для изображений – загружаем в Qt‑ресурсы как раньше
                img = QImage(file_path)
                if not img.isNull():
                    doc.addResource(1, QUrl(file_path), img)

        html_content = "<style>body { font-family: 'Segoe UI', Arial, sans-serif; background: transparent; margin: 0; padding: 10px; } .bubble { display: inline-block; padding: 10px 14px; border-radius: 14px; font-size: 13px; color: #ffffff; line-height: 1.4; } .my-bubble { background-color: rgba(36, 73, 103, 0.95); border: 1px solid rgba(59, 153, 252, 0.15); border-radius: 15px 15px 4px 15px; } .their-bubble { background-color: rgba(26, 26, 26, 0.98); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 15px 15px 15px 4px; } .chat-img { border-radius: 8px; margin-top: 5px; max-width: 250px; max-height: 250px; border: 1px solid rgba(255,255,255,0.1); }</style><div style='width: 100%;'>"
        for sender_name, text, is_me, file_path, msg_id in messages:
            clean_text = text.replace('\n', '<br>')
            
            # Твоя рабочая строка с высотой картинки
            # Если файл существует, определяем тип и выводим соответствующий preview
            if file_path:
                ext = os.path.splitext(file_path)[1].lower()
                if ext in {'.mp4', '.webm', '.ogg'}:
                    media_html = f'<br><video src="{file_path}" controls style="max-width:250px; max-height:250px; border-radius:12px; margin-top:5px;"></video>'
                else:
                    media_html = f'<br><a href="msg_{msg_id}"><img src="{file_path}" height="250" style="border-radius: 12px; margin-top: 5px;" /></a>'
            else:
                media_html = ""
            
            # КОЗЕРОЖИЙ РАСЧЕТ ШИРИНЫ БАБЛА:
            # Если есть картинка — баблу точно нужно 450px.
            # Если текст длинный (больше 40 символов) — тоже 450px.
            # Если текст короткий (код, ссылка) — зажимаем в аккуратные 280px.
            if file_path or len(text) > 40:
                bubble_width = "450"
            else:
                bubble_width = "280"
            if is_me:
                html_content += f'<div align="right" style="margin-bottom: 6px;"><span style="background-color: #2b5278; border-radius: 12px; color: #ffffff; padding: 8px 12px; display: inline; word-wrap: break-word; white-space: pre-wrap; font-size: 13px;">{clean_text}{media_html}</span></div>'
# html_content += f'<table width="100%" border="0" cellspacing="0" cellpadding="0"><tr><td align="right"><table width="{bubble_width}" border="0" cellspacing="0" cellpadding="10" class="my-bubble"><tr><td style="word-wrap: break-word; white-space: pre-wrap;">{clean_text}{media_html}</td></tr></table></td></tr></table></td></tr></table>'
            else:
                html_content += f'<div align="left" style="margin-bottom: 6px;"><span style="background-color: #1e2d3d; border-radius: 12px; color: #ffffff; padding: 8px 12px; display: inline; word-wrap: break-word; white-space: pre-wrap; font-size: 13px;">{clean_text}{media_html}</span></div>'


        # for sender_name, text, is_me, file_path, msg_id in messages:
        #     clean_text = text.replace('\n', '<br>')
            
        #     media_html = f'<br><a href="msg_{msg_id}"><img src="{file_path}" height="250" style="border-radius: 12px; margin-top: 5px;" /></a>' if file_path else ""

        #     # media_html = f'<br><a href="msg_{msg_id}"><div style="margin-top: 5px;"><img src="{file_path}" width="450" style="border-radius: 12px;" /></div></a>' if file_path else ""

        #     # media_html = f'<br><a href="msg_{msg_id}"><img src="{file_path}" class="chat_img" /></a>' if file_path else ""
        #     # media_html = f'<br><a href="msg_{msg_id}"><div style="width: 300px; overflow: hidden; border-radius: 12px; margin-top: 5px;"><img src="{file_path}" width="300" /></div></a>' if file_path else ""
        #     # media_html = f'<br><a href="msg_{msg_id}"><table style="max-width: 350px; width: 100%; margin-top: 5px;"><tr><td><img src="{file_path}" width="100%" style="border-radius: 12px;" /></td></tr></table></a>' if file_path else ""

        #     # media_html = f'<br><a href="msg_{msg_id}"><img src="{file_path}" style="max-width: 400px; max-height: 400px; border-radius: 12px; object-fit: cover;" /></a>' if file_path else ""

        #     if is_me:
        #         # html_content += f'<table width="auto" border="0" cellspacing="0" cellpadding="10" class="my-bubble"><tr><td align="right" class="bubble-text" style="max-width: 450px; word-wrap: break-word; white-space: pre-wrap;">{clean_text}{media_html}</td></tr></table></td></tr></table>'
        #         # html_content += f'<table width="450" border="0" cellspacing="0" cellpadding="10" class="my-bubble" style="word-wrap: break-word; white-space: pre-wrap;"><tr><td>{clean_text}{media_html}</td></tr></table></td></tr></table>'
        #         # html_content += f'<div style="max-width: 450px; float: right; word-wrap: break-word; white-space: pre-wrap;"><table width="100%" border="0" cellspacing="0" cellpadding="10" class="my-bubble"><tr><td>{clean_text}{media_html}</td></tr></table></div></td></tr></table>'
        #         html_content += f'<table width="100%" border="0" cellspacing="0" cellpadding="0"><tr><td align="right"><table width="auto" style="max-width: 450px;" border="0" cellspacing="0" cellpadding="10" class="my-bubble"><tr><td style="word-wrap: break-word; white-space: pre-wrap;">{clean_text}{media_html}</td></tr></table></td></tr></table></td></tr></table>'

        #         # html_content += f'<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom: 12px;"><tr><td align="right" style="padding-left: 25%;"><table width="auto" border="0" cellspacing="0" cellpadding="10" class="my-bubble"><tr><td class="bubble-text">{clean_text}{media_html}</td></tr></table></td></tr></table>'
        #     else:
        #         html_content += f'<table width="100%" border="0" cellspacing="0" cellpadding="0"><tr><td align="left"><table width="auto" style="max-width: 450px;" border="0" cellspacing="0" cellpadding="10" class="their-bubble"><tr><td style="word-wrap: break-word; white-space: pre-wrap;">{clean_text}{media_html}</td></tr></table></td></tr></table></td></tr></table>'

        #         # html_content += f'<div style="max-width: 450px; float: left; word-wrap: break-word; white-space: pre-wrap;"><table width="100%" border="0" cellspacing="0" cellpadding="10" class="their-bubble"><tr><td>{clean_text}{media_html}</td></tr></table></div></td></tr></table>'

        #         # html_content += f'<table width="450" border="0" cellspacing="0" cellpadding="10" class="their-bubble" style="word-wrap: break-word; white-space: pre-wrap;"><tr><td>{clean_text}{media_html}</td></tr></table></td></tr></table>'

        #         # html_content += f'<table width="auto" border="0" cellspacing="0" cellpadding="10" class="their-bubble"><tr><td class="bubble-text" style="max-width: 450px; word-wrap: break-word; white-space: pre-wrap;">{clean_text}{media_html}</td></tr></table></td></tr></table>'

        #         # html_content += f'<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom: 12px;"><tr><td align="left" style="padding-right: 25%;"><table width="auto" border="0" cellspacing="0" cellpadding="10" class="their-bubble"><tr><td class="bubble-text">{clean_text}{media_html}</td></tr></table></td></tr></table>'
        html_content += "</div>"
        self.messages_area.setHtml(html_content)
        self.messages_area.moveCursor(self.messages_area.textCursor().MoveOperation.End)

    def display_profile_info(self, data):
        """Отображение карточки профиля"""
        self.right_stack.setCurrentIndex(2)
        self.lbl_prof_name.setText(f"🏷️ Имя/Название: {data['name']}")
        self.lbl_prof_username.setText(f"🔗 Юзернейм: {data['username']}")
        self.lbl_prof_phone.setText(f"📞 Телефон: {data['phone']}")
        self.lbl_prof_about.setText(f"📝 Описание/Био:\n{data['about']}")
        if data['is_me']:
            self.info_group.setTitle("👤 Мой личный профиль")
            self.edit_group.show()
            self.edit_first_name.setText(data['first_name'])
            self.edit_last_name.setText(data['last_name'])
            self.edit_about.setText(data['about'] if data['about'] != "О себе не заполнено" else "")
        else:
            self.info_group.setTitle("ℹ️ Информация о диалоге")
            self.edit_group.hide()

    def display_privacy_settings(self, data):
        """Отображение приватности"""
        self.lbl_privacy_online.setText(f"🟢 Кто видит статус 'В сети':  <b>{data['online']}</b>")
        self.lbl_privacy_phone.setText(f"📞 Кто видит номер телефона:  <b>{data['phone']}</b>")
        self.lbl_privacy_calls.setText(f"🔒 Кто может мне звонить:  <b>{data['calls']}</b>")

    def display_active_sessions(self, sessions):
        """Отображение активных сессий"""
        self.sessions_list_widget.clear()
        for session_hash, device_info in sessions:
            item = QListWidgetItem(device_info)
            self.sessions_list_widget.addItem(item)
