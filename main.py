import sys

import psycopg2
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from db import get_connection
from patients import PatientsPage
from doctors import DoctorsPage 
from duties import DutiesPage
from appointments import AppointmentsPage
from departments import DepartmentsPage
from medical_records import MedicalRecordsPage
from reports import ReportsPage
from payments import PaymentsPage

STYLE = """
#sidebar { background: #123c44; }
#logo { color: white; font-size: 18px; font-weight: bold; }
#sublogo { color: #b7d3d6; font-size: 11px; }
QListWidget { background: #123c44; border: none; color: white;
              font-size: 14px; outline: none; }
QListWidget::item { padding: 8px; }
QListWidget::item:selected { background: #2f7f86; color: white; }
QListWidget::item:disabled { color: #8fb4b8; }
#content, #page { background: #eef3f3; }
#content QLabel { color: #1f2933; }
#title { font-size: 28px; font-weight: bold; }
#heading { font-size: 16px; font-weight: bold; }
#card { background: white; border: 1px solid #d5dfe0; border-radius: 8px; }
#value { font-size: 26px; font-weight: bold; }
QTableWidget { background: white; color: #1f2933; border: none; }
QHeaderView::section { background: #e4ecec; color: #1f2933;
                       border: none; padding: 8px; font-weight: bold; }
"""


def make_label(text, name=""):
    label = QLabel(text)
    label.setObjectName(name)
    return label


def make_card(title):
    card = QFrame()
    card.setObjectName("card")
    box = QVBoxLayout(card)
    box.addWidget(QLabel(title))
    value = make_label("-", "value")
    box.addWidget(value)
    return card, value


class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        layout.addWidget(make_label("Dashboard", "title"))
        layout.addWidget(QLabel("Clinic database overview"))

        self.values = {}
        top = QHBoxLayout()
        for name in ["Patients", "Doctors", "Appointments", "Departments"]:
            card, self.values[name] = make_card(name)
            top.addWidget(card)
        layout.addLayout(top)

        panel = QFrame()
        panel.setObjectName("card")
        box = QVBoxLayout(panel)
        box.addWidget(make_label("Appointment overview", "heading"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Patient", "Doctor", "Date", "Time"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        box.addWidget(self.table)
        layout.addWidget(panel)

        bottom = QHBoxLayout()
        for name in ["Total payments", "Medical records"]:
            card, self.values[name] = make_card(name)
            bottom.addWidget(card)
        layout.addLayout(bottom)

    def refresh(self):
        conn = None
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT (SELECT COUNT(*) FROM patient),
                       (SELECT COUNT(*) FROM doctor),
                       (SELECT COUNT(*) FROM appointment),
                       (SELECT COUNT(*) FROM department),
                       (SELECT COALESCE(SUM(amount), 0) FROM payment),
                       (SELECT COUNT(*) FROM record)
            """)
            patients, doctors, appointments, departments, total, records = cur.fetchone()
            cur.execute("""
                SELECT p.first_name || ' ' || p.last_name, d.name,
                       a.appointment_date, a.appointment_time
                FROM appointment a
                JOIN patient p ON a.patient_id = p.id
                JOIN doctor d ON a.doctor_id = d.id
                ORDER BY a.id
            """)
            rows = cur.fetchall()
        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
            return
        finally:
            if conn:
                conn.close()

        self.values["Patients"].setText(str(patients))
        self.values["Doctors"].setText(str(doctors))
        self.values["Appointments"].setText(str(appointments))
        self.values["Departments"].setText(str(departments))
        self.values["Total payments"].setText(f"{total:,.2f}")
        self.values["Medical records"].setText(str(records))

        self.table.setRowCount(len(rows))
        for r, (patient, doctor, date, time) in enumerate(rows):
            cells = [patient, doctor,
                     date.strftime("%d %b %Y") if date else "",
                     time.strftime("%H:%M") if time else ""]
            for c, text in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem(text))


app = QApplication(sys.argv)
app.setStyleSheet(STYLE)
window = QMainWindow()
window.setWindowTitle("Clinic Appointment Management System")
window.resize(1100, 700)

sidebar = QWidget()
sidebar.setObjectName("sidebar")
sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
sidebar.setFixedWidth(220)
side = QVBoxLayout(sidebar)
side.addWidget(make_label("✚  ClinicCare", "logo"))
side.addWidget(make_label("Database management", "sublogo"))
menu = QListWidget()
side.addWidget(menu)

pages = QStackedWidget()
pages.setObjectName("content")
dashboard = Dashboard()

sections = {
    "OVERVIEW": ["Dashboard"],
    "ADMINISTRATION": ["Patients", "Doctors", "Departments", "Buildings & Rooms"],
    "CLINICAL OPERATIONS": ["Appointments", "Doctors On Duty", "Medical Records",
                            "Payments", "Reports"],
}
for section, names in sections.items():
    header = QListWidgetItem(section)
    header.setFlags(Qt.ItemFlag.NoItemFlags)
    menu.addItem(header)
    for name in names:
        item = QListWidgetItem(name)
        item.setData(Qt.ItemDataRole.UserRole, pages.count())
        menu.addItem(item)
        if name == "Dashboard":
            pages.addWidget(dashboard)
        elif name == "Patients":
            pages.addWidget(PatientsPage())
        elif name == "Doctors":
            pages.addWidget(DoctorsPage())     
        elif name == "Doctors On Duty":
            pages.addWidget(DutiesPage())    
        elif name == "Appointments":
            pages.addWidget(AppointmentsPage())     
        elif name == "Departments":
            pages.addWidget(DepartmentsPage())
        elif name == "Medical Records":
            pages.addWidget(MedicalRecordsPage())
        elif name == "Reports":
            pages.addWidget(ReportsPage())
        elif name == "Payments":
            pages.addWidget(PaymentsPage())
        else:
            placeholder = make_label(name, "title")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pages.addWidget(placeholder)


def show_page(item):
    index = item.data(Qt.ItemDataRole.UserRole)
    if index is None:
        return
    pages.setCurrentIndex(index)
    if index == 0:
        dashboard.refresh()


menu.currentItemChanged.connect(show_page)

container = QWidget()
layout = QHBoxLayout(container)
layout.setContentsMargins(0, 0, 0, 0)
layout.setSpacing(0)
layout.addWidget(sidebar)
layout.addWidget(pages)
window.setCentralWidget(container)

window.showMaximized()
menu.setCurrentRow(1)
sys.exit(app.exec())