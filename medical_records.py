import sys
import psycopg2

from PySide6.QtCore import QDate

from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDateEdit,
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget
)

from db import get_connection


class MedicalRecordDialog(QDialog):

    def __init__(self, parent=None, record=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit Medical Record" if record else "Add Medical Record"
        )
        self.setMinimumWidth(350)

        form = QFormLayout(self)

        self.patient_box = QComboBox()
        self.doctor_box = QComboBox()

        self.diagnosis_box = QLineEdit()
        self.prescription_box = QLineEdit()

        self.record_date = QDateEdit()
        self.record_date.setCalendarPopup(True)
        self.record_date.setDate(QDate.currentDate())

        form.addRow("Patient:", self.patient_box)
        form.addRow("Doctor:", self.doctor_box)
        form.addRow("Diagnosis:", self.diagnosis_box)
        form.addRow("Prescription:", self.prescription_box)
        form.addRow("Record Date:", self.record_date)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        form.addRow(buttons)

        self.load_patients()
        self.load_doctors()

        if record:
            patient_id, doctor_id, diagnosis, prescription, record_date = record

            self.patient_box.setCurrentIndex(
                self.patient_box.findData(patient_id)
            )

            self.doctor_box.setCurrentIndex(
                self.doctor_box.findData(doctor_id)
            )

            self.diagnosis_box.setText(diagnosis or "")
            self.prescription_box.setText(prescription or "")

            if record_date:
                self.record_date.setDate(
                    QDate(
                        record_date.year,
                        record_date.month,
                        record_date.day
                    )
                )

    def load_patients(self):

        conn = None
        cur = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT id, first_name || ' ' || last_name
                FROM patient
                ORDER BY first_name
            """)

            for patient_id, name in cur.fetchall():
                self.patient_box.addItem(name, patient_id)

        except psycopg2.Error as error:
            QMessageBox.critical(
                self, "Database Error", str(error)
            )

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def load_doctors(self):

        conn = None
        cur = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT id, name
                FROM doctor
                ORDER BY name
            """)

            for doctor_id, name in cur.fetchall():
                self.doctor_box.addItem(name, doctor_id)

        except psycopg2.Error as error:
            QMessageBox.critical(
                self, "Database Error", str(error)
            )

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def values(self):

        return (
            self.patient_box.currentData(),
            self.doctor_box.currentData(),
            self.diagnosis_box.text().strip(),
            self.prescription_box.text().strip(),
            self.record_date.date().toString("yyyy-MM-dd")
        )


class MedicalRecordsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QDialog, QMessageBox {
                background: #eef3f3;
            }

            QLineEdit, QPushButton, QComboBox, QDateEdit {
                background: white;
                color: #1f2933;
                border: 1px solid #9fb3b6;
                border-radius: 4px;
                padding: 7px;
            }

            QComboBox QAbstractItemView {
                background: white;
                color: #1f2933;
            }
        """)

        layout = QVBoxLayout(self)

        title = QLabel("Medical Records")
        title.setObjectName("title")

        layout.addWidget(title)

        row = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Search by patient name or diagnosis"
        )

        row.addWidget(self.search)

        self.add_button(row, "Search", self.load_records)
        self.add_button(row, "Show all", self.show_all)
        self.add_button(row, "+ Add", self.add_record)
        self.add_button(row, "✎ Edit", self.update_record)
        self.add_button(row, "🗑 Delete", self.delete_record)

        layout.addLayout(row)

        self.table = QTableWidget(0, 6)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Patient",
            "Doctor",
            "Diagnosis",
            "Prescription",
            "Record Date"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setStyleSheet("""
            QHeaderView::section {
                background: #eef3f3;
                color: #1f2933;
                padding: 7px;
                border: 1px solid #9fb3b6;
                font-weight: bold;
            }

            QTableWidget {
                background: white;
                color: #1f2933;
                gridline-color: #9fb3b6;
                selection-background-color: #d5e5e5;
                selection-color: #1f2933;
            }
        """)

        layout.addWidget(self.table)

        self.load_records()

    def add_button(self, row, text, action):

        button = QPushButton(text)
        button.clicked.connect(lambda: action())

        row.addWidget(button)

    def run(self, sql, values=()):

        conn = None
        cur = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute(sql, values)

            result = cur.fetchall() if cur.description else True

            conn.commit()

            return result

        except psycopg2.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(
                self, "Database Error", str(error)
            )

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return None

    def load_records(self):

        word = f"%{self.search.text().strip()}%"

        rows = self.run("""
            SELECT
                r.id,
                p.first_name || ' ' || p.last_name,
                d.name,
                r.diagnosis,
                r.prescription,
                r.record_date
            FROM record r
            JOIN patient p ON r.patient_id = p.id
            JOIN doctor d ON r.doctor_id = d.id
            WHERE p.first_name || ' ' || p.last_name ILIKE %s
               OR r.diagnosis ILIKE %s
            ORDER BY r.id
        """, (word, word))

        if rows is None:
            return

        self.table.clearSelection()
        self.table.setRowCount(len(rows))

        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(
                    r, c,
                    QTableWidgetItem(
                        str(value) if value is not None else ""
                    )
                )

    def show_all(self):

        self.search.clear()
        self.load_records()

    def selected_row(self):

        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self, "No Selection",
                "Please select a medical record first."
            )
            return None

        return [
            self.table.item(rows[0].row(), c).text()
            for c in range(6)
        ]

    def save_from_dialog(self, dialog, sql, extra=()):

        while dialog.exec():

            values = dialog.values()

            patient_id, doctor_id, diagnosis, prescription, record_date = values

            if patient_id is None or doctor_id is None:
                QMessageBox.warning(
                    self, "Missing Information",
                    "Please select a patient and a doctor."
                )

            elif not diagnosis:
                QMessageBox.warning(
                    self, "Missing Information",
                    "Please enter a diagnosis."
                )

            elif self.run(sql, values + tuple(extra)):
                self.show_all()
                return

    def add_record(self):

        dialog = MedicalRecordDialog(self)

        self.save_from_dialog(
            dialog,
            """
                INSERT INTO record
                (patient_id, doctor_id, diagnosis,
                 prescription, record_date)
                VALUES (%s, %s, %s, %s, %s)
            """
        )

    def update_record(self):

        row = self.selected_row()

        if not row:
            return

        record = self.run("""
            SELECT patient_id, doctor_id, diagnosis,
                   prescription, record_date
            FROM record
            WHERE id = %s
        """, (int(row[0]),))

        if record is None:
            return

        if not record:
            QMessageBox.warning(
                self, "Error",
                "Medical record not found."
            )
            return

        dialog = MedicalRecordDialog(self, record[0])

        self.save_from_dialog(
            dialog,
            """
                UPDATE record
                SET patient_id = %s,
                    doctor_id = %s,
                    diagnosis = %s,
                    prescription = %s,
                    record_date = %s
                WHERE id = %s
            """,
            (int(row[0]),)
        )

    def delete_record(self):

        row = self.selected_row()

        if not row:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete the medical record for {row[1]}?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:

            if self.run(
                "DELETE FROM record WHERE id = %s",
                (int(row[0]),)
            ):
                self.show_all()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = MedicalRecordsPage()
    window.setWindowTitle("Medical Records")
    window.resize(1000, 600)
    window.show()

    sys.exit(app.exec())