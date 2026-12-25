from PySide6.QtWidgets import (QAbstractItemView, QHeaderView, QLabel,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from db import get_connection


class DepartmentsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Departments")
        title.setObjectName("title")
        layout.addWidget(title)

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT d.dept_code, d.dept_name, b.name
            FROM department d
            LEFT JOIN building b ON d.building_id = b.id
            ORDER BY d.id""")
        rows = cur.fetchall()
        conn.close()

        table = QTableWidget(len(rows), 3)
        table.setHorizontalHeaderLabels(["Code", "Department", "Building"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(str(value or "")))
        layout.addWidget(table)