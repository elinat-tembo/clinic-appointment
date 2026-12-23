import psycopg2
from config import DB_PASSWORD


def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="Clinic Appointment",
        user="postgres",
        password=DB_PASSWORD,
    )
