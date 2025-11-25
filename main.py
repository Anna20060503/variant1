import sys
import sqlite3
import csv
from datetime import date, datetime, timedelta

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QStackedWidget, QMessageBox, QFrame, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QDateEdit, QFileDialog,
    QComboBox, QSpinBox, QDialog, QFormLayout, QDialogButtonBox, QTimeEdit
)
from PyQt6.QtCore import Qt, QTime

STYLESHEET = """
* { font-family: system-ui, -apple-system, Roboto, Arial; color: #E6EEF8; }
QMainWindow, QWidget#MainBg {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #0B1220, stop:1 #0F1724);
}
QFrame#Card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 14px;
    padding: 10px;
}
QLabel#Title { font-size: 26px; font-weight: 700; color: #DFF3FF; margin-bottom: 10px; }
QLabel#Subtitle { font-size: 16px; color: #B8CBE2; margin-bottom: 5px; }
QLineEdit, QDateEdit, QTimeEdit, QComboBox, QSpinBox {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 8px;
    padding: 8px;
    min-height: 25px;
    color: #E6EEF8;
    selection-background-color: #89B4FA;
}
QLineEdit:focus, QDateEdit:focus, QTimeEdit:focus { border: 1px solid #89B4FA; }
QPushButton {
    background: #89B4FA;
    color: #071022;
    border-radius: 8px;
    padding: 10px 15px;
    font-weight: 700;
    border: none;
}
QPushButton:hover { background: #B4D0FC; }
QPushButton#Ghost {
    background: transparent;
    color: #89B4FA;
    border: 1px solid rgba(137,180,250,0.3);
}
QPushButton#Ghost:hover { background: rgba(137,180,250,0.1); }
QPushButton#Danger {
    background: #F38BA8;
    color: #071022;
}
QTableWidget {
    background: rgba(255,255,255,0.02);
    border: 1px solid rgba(255,255,255,0.05);
    border-radius: 10px;
    gridline-color: rgba(255,255,255,0.05);
}
QHeaderView::section {
    background: rgba(0,0,0,0.3);
    padding: 6px;
    font-weight: bold;
    border: none;
}
QTableWidget::item { padding: 5px; }
QTableWidget::item:selected { background: rgba(137,180,250,0.3); }
"""

class Database:
    def __init__(self, db_name='fitness_beauty.db'):
        self.db_name = db_name
        self.init_database()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_database(self):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT,
            full_name TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            membership TEXT,
            membership_end DATE,
            visits_remaining INTEGER DEFAULT 0,
            goals TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS group_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            trainer_id INTEGER,
            hall TEXT,
            date_time DATETIME,
            duration INTEGER,
            max_participants INTEGER,
            current_participants INTEGER DEFAULT 0,
            price REAL DEFAULT 0,
            FOREIGN KEY(trainer_id) REFERENCES users(id)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS class_registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            class_id INTEGER,
            registration_date DATETIME,
            attended INTEGER DEFAULT 0,
            FOREIGN KEY(client_id) REFERENCES clients(id),
            FOREIGN KEY(class_id) REFERENCES group_classes(id)
        )''')

        self._create_default_users(c)
        conn.commit()
        conn.close()

    def _create_default_users(self, c):
        c.execute(
            "INSERT OR IGNORE INTO users (username, password, role, full_name) VALUES ('admin', 'admin', 'admin', 'Главный Админ')")
        c.execute(
            "INSERT OR IGNORE INTO users (username, password, role, full_name) VALUES ('director', 'director', 'director', 'Директор Клуба')")
        c.execute(
            "INSERT OR IGNORE INTO users (username, password, role, full_name) VALUES ('trainer1', 'pass', 'trainer', 'Алексей Тренер')")
        c.execute(
            "INSERT OR IGNORE INTO users (username, password, role, full_name) VALUES ('client1', 'pass', 'client', 'Иван Клиент')")
        c.execute("SELECT id FROM users WHERE username='client1'")
        res = c.fetchone()
        if res:
            uid = res[0]
            c.execute(
                "INSERT OR IGNORE INTO clients (user_id, membership, membership_end, visits_remaining, goals) VALUES (?, ?, ?, ?, ?)",
                (uid, 'Standard', (date.today() + timedelta(days=30)).isoformat(), 10, 'Похудение'))

    def login_user(self, username, password):
        with self.get_connection() as conn:
            cur = conn.execute('SELECT * FROM users WHERE username=? AND password=?', (username, password))
            return cur.fetchone()

    def register_user(self, username, password, full_name, role='client'):
        try:
            with self.get_connection() as conn:
                cur = conn.execute('INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)',
                                   (username, password, role, full_name))
                uid = cur.lastrowid

                if role == 'client':
                    conn.execute(
                        'INSERT INTO clients (user_id, membership, membership_end, visits_remaining, goals) VALUES (?, ?, ?, ?, ?)',
                        (uid, 'Standard', (date.today() + timedelta(days=30)).isoformat(), 10, ''))

                conn.commit()
                return True, None
        except sqlite3.IntegrityError:
            return False, "Пользователь с таким логином уже существует"
        except Exception as e:
            return False, str(e)

    def get_all_users(self):
        with self.get_connection() as conn:
            return conn.execute("SELECT id, username, role, full_name FROM users").fetchall()

    def get_trainers(self):
        with self.get_connection() as conn:
            return conn.execute("SELECT id, full_name FROM users WHERE role='trainer'").fetchall()

    def get_classes(self):
        with self.get_connection() as conn:
            return conn.execute('''
                SELECT gc.id, gc.name, u.full_name, gc.hall, gc.date_time, gc.current_participants, gc.max_participants
                FROM group_classes gc
                LEFT JOIN users u ON gc.trainer_id=u.id
                ORDER BY gc.date_time DESC
            ''').fetchall()

    def add_class(self, name, trainer_id, hall, dt_str, duration, maxp):
        with self.get_connection() as conn:
            conn.execute(
                'INSERT INTO group_classes (name, trainer_id, hall, date_time, duration, max_participants) VALUES (?, ?, ?, ?, ?, ?)',
                (name, trainer_id, hall, dt_str, duration, maxp))
            conn.commit()

    def register_client_to_class(self, user_id, class_id):
        with self.get_connection() as conn:
            c_res = conn.execute("SELECT id FROM clients WHERE user_id=?", (user_id,)).fetchone()
            if not c_res: return False, "Профиль клиента не найден"
            client_id = c_res[0]

            cls = conn.execute("SELECT current_participants, max_participants FROM group_classes WHERE id=?",
                               (class_id,)).fetchone()
            if not cls: return False, "Класс не найден"
            if cls[0] >= cls[1]: return False, "Нет мест"

            check = conn.execute("SELECT id FROM class_registrations WHERE client_id=? AND class_id=?",
                                 (client_id, class_id)).fetchone()
            if check: return False, "Вы уже записаны"

            conn.execute("INSERT INTO class_registrations (client_id, class_id, registration_date) VALUES (?, ?, ?)",
                         (client_id, class_id, datetime.now()))
            conn.execute("UPDATE group_classes SET current_participants = current_participants + 1 WHERE id=?",
                         (class_id,))
            conn.commit()
            return True, "Успешно"

    def get_client_bookings(self, user_id):
        with self.get_connection() as conn:
            return conn.execute('''
                SELECT gc.name, gc.date_time, u.full_name, gc.hall
                FROM class_registrations cr
                JOIN clients c ON cr.client_id = c.id
                JOIN group_classes gc ON cr.class_id = gc.id
                LEFT JOIN users u ON gc.trainer_id = u.id
                WHERE c.user_id = ?
                ORDER BY gc.date_time
            ''', (user_id,)).fetchall()

    def get_trainer_schedule(self, trainer_user_id):
        with self.get_connection() as conn:
            return conn.execute('''
                SELECT gc.name, gc.date_time, IFNULL(u_client.full_name, 'Нет записи'), gc.hall
                FROM group_classes gc
                LEFT JOIN class_registrations cr ON gc.id = cr.class_id
                LEFT JOIN clients c ON cr.client_id = c.id
                LEFT JOIN users u_client ON c.user_id = u_client.id
                WHERE gc.trainer_id = ?
                ORDER BY gc.date_time DESC
            ''', (trainer_user_id,)).fetchall()

class LoginWidget(QWidget):
    def __init__(self, db, on_login_success):
        super().__init__()
        self.db = db
        self.on_login_success = on_login_success
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("Card")
        card.setFixedWidth(350)
        card_layout = QVBoxLayout(card)

        title = QLabel("Фитнес & Бьюти")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Логин")
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Пароль")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)

        login_btn = QPushButton("Войти")
        login_btn.clicked.connect(self.handle_login)

        reg_btn = QPushButton("Регистрация")
        reg_btn.setObjectName("Ghost")
        reg_btn.clicked.connect(self.open_register)

        card_layout.addWidget(title)
        card_layout.addSpacing(20)
        card_layout.addWidget(self.user_input)
        card_layout.addWidget(self.pass_input)
        card_layout.addSpacing(10)
        card_layout.addWidget(login_btn)
        card_layout.addWidget(reg_btn)

        layout.addWidget(card)
        self.setLayout(layout)

    def handle_login(self):
        u = self.user_input.text()
        p = self.pass_input.text()
        user = self.db.login_user(u, p)
        if user:
            user_data = {'id': user[0], 'username': user[1], 'role': user[3], 'name': user[4]}
            self.on_login_success(user_data)
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")

    def open_register(self):
        dlg = RegisterDialog(self.db)
        if dlg.exec():
            QMessageBox.information(self, "Успех", "Регистрация успешна! Теперь войдите.")

class RegisterDialog(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("Регистрация")
        self.setFixedSize(320, 300)
        self.setStyleSheet(STYLESHEET)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        self.inp_user = QLineEdit()
        self.inp_pass = QLineEdit()
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.inp_name = QLineEdit()

        self.inp_role = QComboBox()
        self.inp_role.addItems(["Клиент", "Тренер", "admin", "director"])

        form.addRow("Логин:", self.inp_user)
        form.addRow("Пароль:", self.inp_pass)
        form.addRow("ФИО:", self.inp_name)
        form.addRow("Роль:", self.inp_role)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept_reg)
        btns.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(btns)
        self.setLayout(layout)

    def accept_reg(self):
        u = self.inp_user.text()
        p = self.inp_pass.text()
        n = self.inp_name.text()

        role_map = {
            "Клиент": "client",
            "Тренер": "trainer",
            "admin": "admin",
            "director": "director"
        }
        role_display = self.inp_role.currentText()
        role_code = role_map.get(role_display, "client")

        if not u or not p:
            QMessageBox.warning(self, "Ошибка", "Заполните логин и пароль")
            return

        ok, msg = self.db.register_user(u, p, n, role_code)
        if ok:
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", msg)

class ClientPanel(QWidget):
    def __init__(self, db, user_data):
        super().__init__()
        self.db = db
        self.user = user_data
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        header = QLabel(f"Добро пожаловать, {self.user['name']}")
        header.setObjectName("Title")
        layout.addWidget(header)

        tabs = QTabWidget()

        self.tab_classes = QWidget()
        l1 = QVBoxLayout(self.tab_classes)

        h_ctrl = QHBoxLayout()
        btn_refresh_all = QPushButton("Обновить список")
        btn_refresh_all.setObjectName("Ghost")
        btn_refresh_all.clicked.connect(self.refresh_data)
        h_ctrl.addWidget(QLabel("Доступные тренировки"))
        h_ctrl.addStretch()
        h_ctrl.addWidget(btn_refresh_all)

        self.table_all = QTableWidget()
        self.table_all.setColumnCount(6)
        self.table_all.setHorizontalHeaderLabels(["ID", "Название", "Тренер", "Зал", "Время", "Места"])
        self.table_all.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_all.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_all.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        btn_book = QPushButton("Записаться на выбранную")
        btn_book.clicked.connect(self.book_class)

        l1.addLayout(h_ctrl)
        l1.addWidget(self.table_all)
        l1.addWidget(btn_book)

        self.tab_my = QWidget()
        l2 = QVBoxLayout(self.tab_my)
        self.table_my = QTableWidget()
        self.table_my.setColumnCount(4)
        self.table_my.setHorizontalHeaderLabels(["Название", "Время", "Тренер", "Зал"])
        self.table_my.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_my.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        btn_export_my = QPushButton("Экспорт расписания (Excel)")
        btn_export_my.setObjectName("Ghost")
        btn_export_my.clicked.connect(self.export_my_schedule)

        l2.addWidget(QLabel("Мои записи"))
        l2.addWidget(self.table_my)
        l2.addWidget(btn_export_my)

        tabs.addTab(self.tab_classes, "Расписание")
        tabs.addTab(self.tab_my, "Мои тренировки")

        layout.addWidget(tabs)
        self.setLayout(layout)
        self.refresh_data()

    def refresh_data(self):
        classes = self.db.get_classes()
        self.table_all.setRowCount(0)
        for r, row in enumerate(classes):
            self.table_all.insertRow(r)
            for c, val in enumerate(row):
                if c == 5:
                    val = f"{row[5]} из {row[6]}"
                if c == 6: continue
                self.table_all.setItem(r, c, QTableWidgetItem(str(val)))

        my = self.db.get_client_bookings(self.user['id'])
        self.table_my.setRowCount(0)
        for r, row in enumerate(my):
            self.table_my.insertRow(r)
            for c, val in enumerate(row):
                self.table_my.setItem(r, c, QTableWidgetItem(str(val)))

    def book_class(self):
        cur_row = self.table_all.currentRow()
        if cur_row < 0:
            QMessageBox.warning(self, "Инфо", "Выберите тренировку из списка")
            return

        class_id = int(self.table_all.item(cur_row, 0).text())
        ok, msg = self.db.register_client_to_class(self.user['id'], class_id)
        if ok:
            QMessageBox.information(self, "Успех", "Вы записаны!")
            self.refresh_data()
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def export_my_schedule(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить расписание", "my_schedule.csv", "CSV Files (*.csv)")
        if path:
            try:
                data = self.db.get_client_bookings(self.user['id'])
                with open(path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f, delimiter=';')
                    writer.writerow(["Тренировка", "Дата/Время", "Тренер", "Зал"])
                    writer.writerows(data)
                QMessageBox.information(self, "Успех", f"Расписание сохранено:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

class TrainerPanel(QWidget):
    def __init__(self, db, user_data):
        super().__init__()
        self.db = db
        self.user = user_data
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        header = QLabel(f"Панель Тренера: {self.user['name']}")
        header.setObjectName("Title")
        layout.addWidget(header)

        tabs = QTabWidget()

        tab_sched = QWidget()
        l_sched = QVBoxLayout(tab_sched)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Тренировка", "Дата/Время", "Клиент", "Зал"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        btn_refresh = QPushButton("Обновить записи")
        btn_refresh.setObjectName("Ghost")
        btn_refresh.clicked.connect(self.refresh_data)

        btn_export_tr = QPushButton("Экспорт моего расписания (Excel)")
        btn_export_tr.clicked.connect(self.export_my_schedule)

        l_sched.addWidget(QLabel("Кто записан ко мне:"))
        l_sched.addWidget(self.table)

        h_btns = QHBoxLayout()
        h_btns.addWidget(btn_refresh)
        h_btns.addWidget(btn_export_tr)
        l_sched.addLayout(h_btns)

        tab_create = QWidget()
        l_create = QVBoxLayout(tab_create)
        l_create.setAlignment(Qt.AlignmentFlag.AlignTop)

        form_frame = QFrame()
        form_frame.setObjectName("Card")
        form = QFormLayout(form_frame)

        self.inp_name = QLineEdit()
        self.inp_name.setPlaceholderText("Напр. Йога (Утро)")

        self.inp_hall = QLineEdit()
        self.inp_hall.setPlaceholderText("Напр. Зал А")

        self.inp_date = QDateEdit(date.today())
        self.inp_date.setCalendarPopup(True)

        self.inp_time = QTimeEdit(QTime(10, 0))

        self.inp_max = QSpinBox()
        self.inp_max.setRange(1, 100)
        self.inp_max.setValue(10)

        form.addRow("Название:", self.inp_name)
        form.addRow("Зал:", self.inp_hall)
        form.addRow("Дата:", self.inp_date)
        form.addRow("Время:", self.inp_time)
        form.addRow("Макс. участников:", self.inp_max)

        btn_add = QPushButton("Создать тренировку")
        btn_add.clicked.connect(self.create_class)

        l_create.addWidget(QLabel("Добавить новую тренировку в расписание:"))
        l_create.addWidget(form_frame)
        l_create.addWidget(btn_add)

        tabs.addTab(tab_sched, "Мое Расписание")
        tabs.addTab(tab_create, "Создать Тренировку")

        layout.addWidget(tabs)
        self.setLayout(layout)
        self.refresh_data()

    def refresh_data(self):
        data = self.db.get_trainer_schedule(self.user['id'])
        self.table.setRowCount(0)
        for r, row in enumerate(data):
            self.table.insertRow(r)
            for c, val in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(str(val)))

    def create_class(self):
        name = self.inp_name.text()
        hall = self.inp_hall.text()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите название тренировки")
            return

        d = self.inp_date.date().toString("yyyy-MM-dd")
        t = self.inp_time.time().toString("HH:mm")
        dt_str = f"{d} {t}"
        maxp = self.inp_max.value()

        try:
            self.db.add_class(name, self.user['id'], hall, dt_str, 60, maxp)
            QMessageBox.information(self, "Успех", "Тренировка добавлена в расписание!")
            self.inp_name.clear()
            self.refresh_data()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def export_my_schedule(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить расписание", "trainer_schedule.csv", "CSV Files (*.csv)")
        if path:
            try:
                data = self.db.get_trainer_schedule(self.user['id'])
                with open(path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f, delimiter=';')
                    writer.writerow(["Тренировка", "Дата/Время", "Клиент", "Зал"])
                    writer.writerows(data)
                QMessageBox.information(self, "Успех", f"Файл сохранен:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

class AdminPanel(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Панель Администратора", objectName="Title"))

        tabs = QTabWidget()

        t1 = QWidget()
        l1 = QVBoxLayout(t1)

        form_frame = QFrame(objectName="Card")
        fl = QFormLayout(form_frame)
        self.c_name = QLineEdit()
        self.c_hall = QLineEdit()
        self.c_date = QDateEdit(date.today())
        self.c_time = QLineEdit("18:00")
        self.c_max = QSpinBox()
        self.c_max.setValue(10)

        self.c_trainer = QComboBox()
        trainers = self.db.get_trainers()
        for t in trainers:
            self.c_trainer.addItem(t[1], t[0])

        fl.addRow("Название:", self.c_name)
        fl.addRow("Зал:", self.c_hall)
        fl.addRow("Дата:", self.c_date)
        fl.addRow("Время:", self.c_time)
        fl.addRow("Тренер:", self.c_trainer)
        fl.addRow("Мест:", self.c_max)

        btn_add = QPushButton("Создать тренировку")
        btn_add.clicked.connect(self.add_class)

        l1.addWidget(form_frame)
        l1.addWidget(btn_add)

        t2 = QWidget()
        l2 = QVBoxLayout(t2)
        self.table_users = QTableWidget()
        self.table_users.setColumnCount(4)
        self.table_users.setHorizontalHeaderLabels(["ID", "Login", "Role", "Name"])
        self.table_users.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        btn_u_load = QPushButton("Загрузить пользователей")
        btn_u_load.clicked.connect(self.load_users)

        l2.addWidget(self.table_users)
        l2.addWidget(btn_u_load)

        tabs.addTab(t1, "Управление Занятиями")
        tabs.addTab(t2, "Пользователи")
        layout.addWidget(tabs)
        self.setLayout(layout)

    def add_class(self):
        name = self.c_name.text()
        hall = self.c_hall.text()
        d = self.c_date.date().toString("yyyy-MM-dd")
        t = self.c_time.text()
        dt = f"{d} {t}"
        tid = self.c_trainer.currentData()
        mx = self.c_max.value()

        if not name or not tid: return

        self.db.add_class(name, tid, hall, dt, 60, mx)
        QMessageBox.information(self, "OK", "Занятие добавлено")

    def load_users(self):
        users = self.db.get_all_users()
        self.table_users.setRowCount(0)
        for r, row in enumerate(users):
            self.table_users.insertRow(r)
            for c, val in enumerate(row):
                self.table_users.setItem(r, c, QTableWidgetItem(str(val)))

class DirectorPanel(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Кабинет Директора", objectName="Title"))

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Логин", "Роль", "ФИО"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        btn_load = QPushButton("Показать всех пользователей")
        btn_load.clicked.connect(self.load_data)

        layout.addWidget(self.table)
        layout.addWidget(btn_load)
        self.setLayout(layout)
        self.load_data()

    def load_data(self):
        users = self.db.get_all_users()
        self.table.setRowCount(0)
        for r, row in enumerate(users):
            self.table.insertRow(r)
            for c, val in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(str(val)))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fitness Pro System")
        self.resize(900, 600)

        self.db = Database()

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.login_widget = LoginWidget(self.db, self.on_login_success)
        self.stack.addWidget(self.login_widget)

        self.current_user = None

    def on_login_success(self, user_data):
        self.current_user = user_data

        role = user_data['role']
        panel = None

        if role == 'client':
            panel = ClientPanel(self.db, user_data)
        elif role == 'trainer':
            panel = TrainerPanel(self.db, user_data)
        elif role == 'admin':
            panel = AdminPanel(self.db)
        elif role == 'director':
            panel = DirectorPanel(self.db)
        else:
            panel = QLabel("Неизвестная роль")

        container = QWidget()
        layout = QVBoxLayout(container)

        top_bar = QHBoxLayout()
        top_bar.addStretch()
        btn_logout = QPushButton("Выход")
        btn_logout.setObjectName("Danger")
        btn_logout.setFixedWidth(100)
        btn_logout.clicked.connect(self.logout)
        top_bar.addWidget(btn_logout)

        layout.addLayout(top_bar)
        layout.addWidget(panel)

        self.stack.addWidget(container)
        self.stack.setCurrentWidget(container)

    def logout(self):
        self.current_user = None
        self.stack.setCurrentIndex(0)

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()