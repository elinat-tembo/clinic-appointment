import sys
import psycopg2

from PySide6.QtCore import QDate, QTime

from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDateEdit,
    QTimeEdit, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget
)

from db import get_connection


class AppointmentDialog(QDialog):

    def __init__(self, parent=None, appointment=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit Appointment" if appointment else "Add Appointment"
        )
        self.setMinimumWidth(350)

        form = QFormLayout(self)

        self.patient_box = QComboBox()
        self.doctor_box = QComboBox()

        self.date_box = QDateEdit()
        self.date_box.setCalendarPopup(True)
        self.date_box.setDate(QDate.currentDate())

        self.time_box = QTimeEdit()
        self.time_box.setTime(QTime.currentTime())

        form.addRow("Patient:", self.patient_box)
        form.addRow("Doctor:", self.doctor_box)
        form.addRow("Date:", self.date_box)
        form.addRow("Time:", self.time_box)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        form.addRow(buttons)

        self.load_patients()
        self.load_doctors()

        if appointment:
            patient_id, doctor_id, appointment_date, appointment_time = appointment

            self.patient_box.setCurrentIndex(
                self.patient_box.findData(patient_id)
            )

            self.doctor_box.setCurrentIndex(
                self.doctor_box.findData(doctor_id)
            )

            self.date_box.setDate(
                QDate(
                    appointment_date.year,
                    appointment_date.month,
                    appointment_date.day
                )
            )

            self.time_box.setTime(
                QTime(
                    appointment_time.hour,
                    appointment_time.minute,
                    appointment_time.second
                )
            )

    def load_patients(self):

        conn = None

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
            if conn:
                conn.close()

    def load_doctors(self):

        conn = None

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
            if conn:
                conn.close()


class AppointmentsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QDialog, QMessageBox { background: #eef3f3; }
            QLineEdit, QPushButton, QComboBox, QDateEdit, QTimeEdit {
                background: white; color: #1f2933;
                border: 1px solid #9fb3b6; border-radius: 4px; padding: 7px; }
            QComboBox QAbstractItemView { background: white; color: #1f2933; }
        """)

        layout = QVBoxLayout(self)

        title = QLabel("Appointments")
        title.setObjectName("title")

        layout.addWidget(title)

        search_row = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by patient name")

        search_button = QPushButton("Search")
        search_button.clicked.connect(self.search_appointments)

        show_all_button = QPushButton("Show all")
        show_all_button.clicked.connect(self.load_appointments)

        add_button = QPushButton("+ Add")
        add_button.clicked.connect(self.add_appointment)

        edit_button = QPushButton("✎ Edit")
        edit_button.clicked.connect(self.edit_appointment)

        delete_button = QPushButton("🗑 Delete")
        delete_button.clicked.connect(self.delete_appointment)

        search_row.addWidget(self.search)
        search_row.addWidget(search_button)
        search_row.addWidget(show_all_button)
        search_row.addWidget(add_button)
        search_row.addWidget(edit_button)
        search_row.addWidget(delete_button)

        layout.addLayout(search_row)

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Patient",
            "Doctor",
            "Appointment Date",
            "Appointment Time"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        layout.addWidget(self.table)

        self.load_appointments()

    def load_appointments(self):

        conn = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT a.id,
                       p.first_name || ' ' || p.last_name,
                       d.name,
                       a.appointment_date,
                       a.appointment_time
                FROM appointment a
                JOIN patient p ON a.patient_id = p.id
                JOIN doctor d ON a.doctor_id = d.id
                ORDER BY a.id
            """)

            rows = cur.fetchall()

        except psycopg2.Error as error:
            QMessageBox.critical(
                self, "Database Error", str(error)
            )
            return

        finally:
            if conn:
                conn.close()

        self.table.setRowCount(len(rows))

        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(
                    r, c, QTableWidgetItem(str(value or ""))
                )

    def search_appointments(self):

        word = f"%{self.search.text().strip()}%"

        conn = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT a.id,
                       p.first_name || ' ' || p.last_name,
                       d.name,
                       a.appointment_date,
                       a.appointment_time
                FROM appointment a
                JOIN patient p ON a.patient_id = p.id
                JOIN doctor d ON a.doctor_id = d.id
                WHERE p.first_name || ' ' || p.last_name ILIKE %s
                ORDER BY a.id
            """, (word,))

            rows = cur.fetchall()

        except psycopg2.Error as error:
            QMessageBox.critical(
                self, "Database Error", str(error)
            )
            return

        finally:
            if conn:
                conn.close()

        self.table.setRowCount(len(rows))

        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(
                    r, c, QTableWidgetItem(str(value or ""))
                )

    def add_appointment(self):

        dialog = AppointmentDialog(self)

        if dialog.exec() == QDialog.DialogCode.Accepted:

            patient_id = dialog.patient_box.currentData()
            doctor_id = dialog.doctor_box.currentData()

            date = dialog.date_box.date().toString("yyyy-MM-dd")
            time = dialog.time_box.time().toString("HH:mm:ss")

            if patient_id is None or doctor_id is None:
                QMessageBox.warning(
                    self, "Missing Information",
                    "Please select a patient and a doctor."
                )
                return

            conn = None

            try:
                conn = get_connection()
                cur = conn.cursor()

                cur.execute("""
                    INSERT INTO appointment
                    (patient_id, doctor_id, appointment_date, appointment_time)
                    VALUES (%s, %s, %s, %s)
                """, (patient_id, doctor_id, date, time))

                conn.commit()

                QMessageBox.information(
                    self, "Success",
                    "Appointment added successfully!"
                )

                self.search.clear()
                self.load_appointments()

            except psycopg2.Error as error:

                if conn:
                    conn.rollback()

                QMessageBox.critical(
                    self, "Database Error", str(error)
                )

            finally:
                if conn:
                    conn.close()

    def edit_appointment(self):

        selected_row = self.table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self, "No Selection",
                "Please select an appointment to edit."
            )
            return

        appointment_id = int(
            self.table.item(selected_row, 0).text()
        )

        conn = None

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT patient_id, doctor_id,
                       appointment_date, appointment_time
                FROM appointment
                WHERE id = %s
            """, (appointment_id,))

            appointment = cur.fetchone()

        except psycopg2.Error as error:
            QMessageBox.critical(
                self, "Database Error", str(error)
            )
            return

        finally:
            if conn:
                conn.close()

        if appointment is None:
            return

        dialog = AppointmentDialog(self, appointment)

        if dialog.exec() == QDialog.DialogCode.Accepted:

            patient_id = dialog.patient_box.currentData()
            doctor_id = dialog.doctor_box.currentData()

            date = dialog.date_box.date().toString("yyyy-MM-dd")
            time = dialog.time_box.time().toString("HH:mm:ss")

            conn = None

            try:
                conn = get_connection()
                cur = conn.cursor()

                cur.execute("""
                    UPDATE appointment
                    SET patient_id = %s,
                        doctor_id = %s,
                        appointment_date = %s,
                        appointment_time = %s
                    WHERE id = %s
                """, (
                    patient_id,
                    doctor_id,
                    date,
                    time,
                    appointment_id
                ))

                conn.commit()

                QMessageBox.information(
                    self, "Success",
                    "Appointment updated successfully!"
                )

                self.search.clear()
                self.load_appointments()

            except psycopg2.Error as error:

                if conn:
                    conn.rollback()

                QMessageBox.critical(
                    self, "Database Error", str(error)
                )

            finally:
                if conn:
                    conn.close()

    def delete_appointment(self):

        selected_row = self.table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self, "No Selection",
                "Please select an appointment to delete."
            )
            return

        appointment_id = int(
            self.table.item(selected_row, 0).text()
        )

        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this appointment?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:

            conn = None

            try:
                conn = get_connection()
                cur = conn.cursor()

                cur.execute("""
                    DELETE FROM appointment
                    WHERE id = %s
                """, (appointment_id,))

                conn.commit()

                QMessageBox.information(
                    self, "Success",
                    "Appointment deleted successfully!"
                )

                self.search.clear()
                self.load_appointments()

            except psycopg2.Error as error:

                if conn:
                    conn.rollback()

                QMessageBox.critical(
                    self, "Database Error", str(error)
                )

            finally:
                if conn:
                    conn.close()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = AppointmentsPage()
    window.setWindowTitle("Appointments")
    window.resize(1000, 600)
    window.show()

    sys.exit(app.exec())