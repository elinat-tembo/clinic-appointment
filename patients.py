import psycopg2
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from db import get_connection


class PatientDialog(QDialog):
    """The pop-up form used for both Add and Edit."""

    def __init__(self, parent, title, values=("", "", "", "")):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(350)
        form = QFormLayout(self)
        self.boxes = []
        fields = [("Code", 20), ("First name", 30),
                  ("Last name", 30), ("Contact", 15)]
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


class PatientsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QDialog, QMessageBox { background: #eef3f3; }
            QLineEdit, QPushButton { background: white; color: #1f2933;
                border: 1px solid #9fb3b6; border-radius: 4px; padding: 7px; }
        """)
        layout = QVBoxLayout(self)

        title = QLabel("Patients")
        title.setObjectName("title")
        layout.addWidget(title)

        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by code or name")
        row.addWidget(self.search)
        self.add_button(row, "Search", self.load_patients)
        self.add_button(row, "Show all", self.show_all)
        self.add_button(row, "+ Add", self.add_patient)
        self.add_button(row, "✎ Edit", self.update_patient)
        self.add_button(row, "🗑 Delete", self.delete_patient)
        layout.addLayout(row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Code", "First name", "Last name", "Contact"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        self.load_patients()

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
            QMessageBox.warning(self, "Error", "That patient code already exists.")
        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
        finally:
            if conn:
                conn.close()
        return None

    def load_patients(self):
        word = f"%{self.search.text().strip()}%"
        rows = self.run("""
            SELECT id, patient_code, first_name, last_name, contact
            FROM patient
            WHERE patient_code ILIKE %s
               OR first_name || ' ' || last_name ILIKE %s
            ORDER BY id""", (word, word))
        if rows is None:
            return
        self.table.clearSelection()
        self.table.setRowCount(len(rows))
        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(r, c, QTableWidgetItem(str(value or "")))

    def show_all(self):
        self.search.clear()
        self.load_patients()

    def selected_row(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "No selection", "Click a patient first.")
            return None
        return [self.table.item(rows[0].row(), c).text() for c in range(5)]

    def save_from_dialog(self, dialog, sql, extra=()):
        # keeps the pop-up open until the details are saved or cancelled
        while dialog.exec():
            values = dialog.values()
            code, first, last, contact = values
            if not code or not first or not last:
                QMessageBox.warning(self, "Missing details",
                                    "Code, first name and last name are required.")
            elif contact and not contact.lstrip("+").isdigit():
                QMessageBox.warning(self, "Invalid contact",
                                    "Contact must be digits, with an optional +.")
            elif self.run(sql, values + list(extra)):
                self.show_all()
                return

    def add_patient(self):
        self.save_from_dialog(PatientDialog(self, "Add patient"), """
            INSERT INTO patient (patient_code, first_name, last_name, contact)
            VALUES (%s, %s, %s, %s)""")

    def update_patient(self):
        row = self.selected_row()
        if row:
            self.save_from_dialog(PatientDialog(self, "Edit patient", row[1:]), """
                UPDATE patient SET patient_code = %s, first_name = %s,
                       last_name = %s, contact = %s
                WHERE id = %s""", [int(row[0])])

    def delete_patient(self):
        row = self.selected_row()
        if not row:
            return
        answer = QMessageBox.question(
            self, "Delete patient",
            f"Delete {row[2]} {row[3]}? Their appointments, records and "
            "payments will be deleted too.")
        if answer == QMessageBox.StandardButton.Yes:
            if self.run("DELETE FROM patient WHERE id = %s", (int(row[0]),)):
                self.show_all()