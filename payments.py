import sys
import psycopg2
from decimal import Decimal, InvalidOperation

from PySide6.QtCore import QDate

from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDateEdit,
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget
)

from db import get_connection

class PaymentDialog(QDialog):

    def __init__(self, parent=None, record=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit Payment" if record else "Add Payment"
        )
        self.setMinimumWidth(350)

        form = QFormLayout(self)

        self.patient_box = QComboBox()
        self.mode_box = QComboBox()

        self.mode_box.addItems([
            "Cash payment",
            "Card payment",
            "Online transfer"
        ])

        self.amount_box = QLineEdit()

        self.payment_date = QDateEdit()
        self.payment_date.setCalendarPopup(True)
        self.payment_date.setDate(QDate.currentDate())

        form.addRow("Patient:", self.patient_box)
        form.addRow("Payment Mode:", self.mode_box)
        form.addRow("Amount:", self.amount_box)
        form.addRow("Payment Date:", self.payment_date)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        form.addRow(buttons)

        self.load_patients()

        if record:
            patient_id, mode, amount, payment_date = record

            self.patient_box.setCurrentIndex(
                self.patient_box.findData(patient_id)
            )

            self.mode_box.setCurrentText(mode)
            self.amount_box.setText(str(amount))

            if payment_date:
                self.payment_date.setDate(
                    QDate(
                        payment_date.year,
                        payment_date.month,
                        payment_date.day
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

    def values(self):

        return (
            self.patient_box.currentData(),
            self.mode_box.currentText(),
            self.amount_box.text().strip(),
            self.payment_date.date().toString("yyyy-MM-dd")
        )

class PaymentsPage(QWidget):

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

        title = QLabel("Payments")
        title.setObjectName("title")

        layout.addWidget(title)

        row = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Search by patient name..."
        )

        row.addWidget(self.search)

        self.add_button(row, "Search", self.load_payments)
        self.add_button(row, "Show all", self.show_all)
        self.add_button(row, "+ Add", self.add_payment)
        self.add_button(row, "✎ Edit", self.update_payment)
        self.add_button(row, "🗑 Delete", self.delete_payment)

        layout.addLayout(row)

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Patient",
            "Payment Mode",
            "Amount",
            "Payment Date"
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

        self.load_payments()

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

    def load_payments(self):

        word = f"%{self.search.text().strip()}%"

        rows = self.run("""
            SELECT
                py.id,
                p.first_name || ' ' || p.last_name,
                py.mode,
                py.amount,
                py.payment_date
            FROM payment py
            JOIN patient p ON py.patient_id = p.id
            WHERE p.first_name || ' ' || p.last_name ILIKE %s
            ORDER BY py.id
        """, (word,))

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
        self.load_payments()

    def selected_row(self):

        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self, "No Selection",
                "Please select a payment first."
            )
            return None

        return [
            self.table.item(rows[0].row(), c).text()
            for c in range(5)
        ]

    def save_from_dialog(self, dialog, sql, extra=()):

        while dialog.exec():

            values = dialog.values()

            patient_id, mode, amount, payment_date = values

            if patient_id is None:
                QMessageBox.warning(
                    self, "Missing Information",
                    "Please select a patient."
                )

            elif not mode:
                QMessageBox.warning(
                    self, "Missing Information",
                    "Please select a payment mode."
                )

            else:
                try:
                    amount = Decimal(amount)

                    if not amount.is_finite() or amount <= 0:
                        raise InvalidOperation

                except InvalidOperation:
                    QMessageBox.warning(
                        self, "Invalid Amount",
                        "Please enter a valid amount greater than zero."
                    )
                    continue

                if self.run(
                    sql,
                    (patient_id, mode, amount, payment_date) + tuple(extra)
                ):
                    self.show_all()
                    return

    def add_payment(self):

        dialog = PaymentDialog(self)

        self.save_from_dialog(
            dialog,
            """
                INSERT INTO payment
                (patient_id, mode, amount, payment_date)
                VALUES (%s, %s, %s, %s)
            """
        )

    def update_payment(self):

        row = self.selected_row()

        if not row:
            return

        payment = self.run("""
            SELECT patient_id, mode, amount, payment_date
            FROM payment
            WHERE id = %s
        """, (int(row[0]),))

        if payment is None:
            return

        if not payment:
            QMessageBox.warning(
                self, "Error",
                "Payment not found."
            )
            return

        dialog = PaymentDialog(self, payment[0])

        self.save_from_dialog(
            dialog,
            """
                UPDATE payment
                SET patient_id = %s,
                    mode = %s,
                    amount = %s,
                    payment_date = %s
                WHERE id = %s
            """,
            (int(row[0]),)
        )

    def delete_payment(self):

        row = self.selected_row()

        if not row:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete the payment for {row[1]}?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:

            if self.run(
                "DELETE FROM payment WHERE id = %s",
                (int(row[0]),)
            ):
                self.show_all()

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = PaymentsPage()
    window.setWindowTitle("Payments")
    window.resize(1000, 600)
    window.show()

    sys.exit(app.exec())
