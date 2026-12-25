import psycopg2
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from db import get_connection


class DutiesDialog(QDialog):
    """The pop-up form used for both Add and Edit."""

    def __init__(self, parent, title, values=("", "", "", "", "", "")):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(350)
        form = QFormLayout(self)
        self.boxes = []
        fields = [("doctor_id", 10), ("duty_date", 10), ("start_time", 8), ("end_time", 8)]
                 
        for (name, length), value in zip(fields, values):
            box = QLineEdit(value)
            box.setMaxLength(length)
            form.addRow(name, box)
            self.boxes.append(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        return [box.text().strip() for box in self.boxes]


class DutiesPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QDialog, QMessageBox { background: #eef3f3; }
            QLineEdit, QPushButton { background: white; color: #1f2933;
                border: 1px solid #9fb3b6; border-radius: 4px; padding: 7px; }
        """)
        layout = QVBoxLayout(self)

        title = QLabel("Doctors on Duty")
        title.setObjectName("title")
        layout.addWidget(title)

        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by doctor_id or name")
        row.addWidget(self.search)
        self.add_button(row, "Search", self.load_duties)
        self.add_button(row, "Show all", self.show_all)
        self.add_button(row, "+ Add", self.add_duty)
        self.add_button(row, "✎ Edit", self.update_duty)
        self.add_button(row, "🗑 Delete", self.delete_duty)
        layout.addLayout(row)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Doctor ID", "Doctor Name", "Duty Date", "Start Time", "End Time"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        self.load_duties()

    def add_button(self, row, text, action):
        button = QPushButton(text)
        button.clicked.connect(lambda: action())
        row.addWidget(button)

    def run(self, sql, values=()):
        """Run one query. Returns the rows, True for a change, or None on error."""
        conn = None
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(sql, values)
            result = cur.fetchall() if cur.description else True
            conn.commit()
            return result
        except psycopg2.errors.UniqueViolation:
            QMessageBox.warning(self, "Error", "That duty already exists.")
        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
        finally:
            if conn:
                conn.close()
        return None

    def load_duties(self):
        word = f"%{self.search.text().strip()}%"
        rows = self.run("""
            SELECT duty.id, duty.doctor_id, d.name, duty.duty_date, duty.start_time, duty.end_time
            FROM duty
            JOIN doctor d ON duty.doctor_id = d.id
            WHERE duty.doctor_id::text ILIKE %s
               OR duty.duty_date::text ILIKE %s
               OR d.name ILIKE %s
            ORDER BY duty.id""", (word, word,word))
        if rows is None:
            return
        self.table.clearSelection(),
        self.table.setRowCount(len(rows))
        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(r, c, QTableWidgetItem(str(value or "")))

    def show_all(self):
        self.search.clear()
        self.load_duties()

    def selected_row(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "No selection", "Click a duty first.")
            return None
        return [self.table.item(rows[0].row(), c).text() for c in range(6)]

    def save_from_dialog(self, dialog, sql, extra=()):
        # keeps the pop-up open until the details are saved or cancelled
        while dialog.exec():
            values = dialog.values()
            doctor_id, duty_date, start_time, end_time = values
            if not doctor_id or not duty_date or not start_time or not end_time:
                QMessageBox.warning(self, "Missing details",
                                    "doctor_id,duty_date, start_time and end_time are required.")
          
            elif self.run(sql, values + list(extra)):
                self.show_all()
                return

    def add_duty(self):
        self.save_from_dialog(DutiesDialog(self, "Add duty"), """
            INSERT INTO duty (doctor_id, duty_date, start_time, end_time)
            VALUES (%s, %s, %s, %s)""")

    def update_duty(self):
        row = self.selected_row()
        if row:
            self.save_from_dialog(DutiesDialog(self, "Edit duty", row[1:2] + row[3:6]), """
                UPDATE duty SET doctor_id = %s, duty_date = %s, start_time = %s, end_time = %s
                WHERE id = %s""", [int(row[0])])

    def delete_duty(self):
        row = self.selected_row()
        if not row:
            return
        answer = QMessageBox.question(
            self, "Delete duty",
                       f"Delete {row[2]}'s duty on {row[3]}? This action cannot be undone.")
        if answer == QMessageBox.StandardButton.Yes:
            if self.run("DELETE FROM duty WHERE id = %s", (int(row[0]),)):
                self.show_all()