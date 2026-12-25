import psycopg2
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QLabel, QMessageBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from db import get_connection

class ReportsPage(QWidget):
    def __init__ (self):
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Reports")
        title.setObjectName("title")
        layout.addWidget(title)

        heading = QLabel("Appointments per doctor")
        heading.setObjectName("heading")
        layout.addWidget(heading)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Doctor", "Total appointments"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        heading2 = QLabel("Payments per Patient")
        heading2.setObjectName("heading")
        layout.addWidget(heading2)

        self.payments_table = QTableWidget(0, 4)
        self.payments_table.setHorizontalHeaderLabels(
            ["Patient", "Payments", "Total paid", "Average payment"])
        self.payments_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.payments_table.verticalHeader().setVisible(False)
        self.payments_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.payments_table)

        self.load_report()
        self.load_payments_report()

    def load_report(self):
        conn = None
        cur = None
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT d.name, COUNT(a.id) AS total
                FROM doctor d 
                LEFT JOIN appointment a ON a.doctor_id = d.id
                GROUP BY d.id, d.name
                ORDER BY total DESC, d.name;""")
            rows = cur.fetchall()
            self.table.setRowCount(len(rows))
            for r, data in enumerate(rows):
                for c, value in enumerate(data):
                    self.table.setItem(r, c, QTableWidgetItem(str(value)))

        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def load_payments_report(self):
        conn = None 
        cur = None
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT p.first_name || ' ' || p.last_name,
                       COUNT(py.id),
                       COALESCE(SUM(py.amount), 0),
                       COALESCE(ROUND(AVG(py.amount), 2), 0)
                FROM patient p
                LEFT JOIN payment py ON py.patient_id = p.id
                GROUP BY p.id, p.first_name, p.last_name
                ORDER BY SUM(py.amount) DESC NULLS LAST;""")
            rows = cur.fetchall()
            self.payments_table.setRowCount(len(rows))
            for r, data in enumerate(rows):
                for c, value in enumerate(data):
                    self.payments_table.setItem(
                        r, c, QTableWidgetItem(str(value)))

        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    page = ReportsPage()
    page.resize(700, 400)
    page.show()
    sys.exit(app.exec())