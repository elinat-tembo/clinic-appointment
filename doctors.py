import psycopg2
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from db import get_connection


class DoctorDialog(QDialog):
    """The pop-up form used for both Add and Edit."""

    def __init__(self, parent, title,  departments ,values=("", "", "", "","")):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(350)
        form = QFormLayout(self)
        self.boxes = []
        fields = [("name", 20), ("salary", 9),
                   ("Contact", 20),("email", 50)]
        for (name, length), value in zip(fields, values):
            box = QLineEdit(value)
            box.setMaxLength(length)
            form.addRow(name, box)
            self.boxes.append(box)
        self.department = QComboBox()
        for dept_id, dept_name in departments:
            self.department.addItem(dept_name, dept_id)
        index = self.department.findText(values[4])
        if index >= 0:
            self.department.setCurrentIndex(index)
        form.addRow("Department", self.department)    
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        return [box.text().strip() for box in self.boxes] + [self.department.currentData()]


class DoctorsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QDialog, QMessageBox { background: #eef3f3; }
            QLineEdit, QPushButton ,QComboBox{ background: white; color: #1f2933;
                border: 1px solid #9fb3b6; border-radius: 4px; padding: 7px;}
                 QComboBox QAbstractItemView { background: white; color: #1f2933;
                selection-background-color: #2f7f86; selection-color: white; }
        """)
        layout = QVBoxLayout(self)

        title = QLabel("Doctors")
        title.setObjectName("title")
        layout.addWidget(title)

        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by  name")
        row.addWidget(self.search)
        self.add_button(row, "Search", self.load_doctors)
        self.add_button(row, "Show all", self.show_all)
        self.add_button(row, "+ Add", self.add_doctor)
        self.add_button(row, "✎ Edit", self.update_doctor)
        self.add_button(row, "🗑 Delete", self.delete_doctor)
        layout.addLayout(row)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "Salary", "Contact", "Email" ,"Department"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        self.load_doctors()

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
            QMessageBox.warning(self, "Error", "That doctor already exists.")
        except psycopg2.Error as error:
            QMessageBox.critical(self, "Database error", str(error))
        finally:
            if conn:
                conn.close()
        return None

    def load_doctors(self):
        word = f"%{self.search.text().strip()}%"
        rows = self.run("""
            SELECT d.id, d.name, d.salary, d.contact, d.email, dep.dept_name
            FROM doctor d
            LEFT JOIN department dep ON dep.id =d.department_id
            WHERE d.name ILIKE %s
               OR d.contact ILIKE %s
            ORDER BY d.id""", (word, word))
        if rows is None:
            return
        self.table.clearSelection()
        self.table.setRowCount(len(rows))
        for r, data in enumerate(rows):
            for c, value in enumerate(data):
                self.table.setItem(r, c, QTableWidgetItem(str(value or "")))

    def show_all(self):
        self.search.clear()
        self.load_doctors()

    def selected_row(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "No selection", "Click a doctor first.")
            return None
        return [self.table.item(rows[0].row(), c).text() for c in range(6)]

    def save_from_dialog(self, dialog, sql, extra=()):
        # keeps the pop-up open until the details are saved or cancelled
        while dialog.exec():
            values = dialog.values()
            name, salary, contact, email, department_id = values
            if not name or not salary or not contact:
                QMessageBox.warning(self, "Missing details",
                                    "name, salary and contact are required.")
            elif contact and not contact.lstrip("+").isdigit():
                 QMessageBox.warning(self, "Invalid contact",
                                    "Contact must be digits, with an optional +.")
            elif email and "@" not in email:
                QMessageBox.warning(self, "Invalid email",
                                    "Email must contain @.")
            elif not salary.replace(".", "", 1).isdigit():
                QMessageBox.warning(self, "Invalid salary",
                                    "Salary must be a number.")
            elif float(salary) >= 1000000:
                QMessageBox.warning(self, "Invalid salary",
                                    "Salary must be less than 1,000,000.")
             
            elif self.run(sql, values + list(extra)):
                self.show_all()
                return
    def departments(self):
        return self.run("SELECT id, dept_name FROM department ORDER BY dept_name")

    def add_doctor(self):
        self.save_from_dialog(DoctorDialog(self, "Add doctor", self.departments()), """
            INSERT INTO doctor (name, salary, contact, email, department_id)
            VALUES (%s, %s, %s, %s, %s)""")

    def update_doctor(self):
        row = self.selected_row()
        if row:
            self.save_from_dialog(DoctorDialog(self, "Edit doctor", self.departments(), row[1:]), """
                UPDATE doctor SET name = %s, salary = %s, contact = %s, email = %s, department_id = %s
                WHERE id = %s""", [int(row[0])])

    def delete_doctor(self):
        row = self.selected_row()
        if not row:
            return
        answer = QMessageBox.question(
            self, "Delete doctor",
            f"Delete {row[1]} ? Their appointments, records and "
            f"duties will be deleted too.")
        if answer == QMessageBox.StandardButton.Yes:
            if self.run("DELETE FROM doctor WHERE id = %s", (int(row[0]),)):
                self.show_all()