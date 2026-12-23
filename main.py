import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget

app = QApplication(sys.argv)

window = QMainWindow()
window.setWindowTitle("Clinic Appointment System")
window.resize(900, 600)

tabs = QTabWidget()
tabs.addTab(QWidget(), "Patients")
tabs.addTab(QWidget(), "Appointments")
window.setCentralWidget(tabs)

window.show()
sys.exit(app.exec())
