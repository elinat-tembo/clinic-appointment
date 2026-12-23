import psycopg2

conn = None
cur = None

try:
    conn = psycopg2.connect(
    host="localhost",
    database="Clinic Appointment",
    user="postgres",
    password="YOUR_PASSWORD"
    )

    cur = conn.cursor()

    #Changed doctor now stores department_id so we JOIN to ge the name
    cur.execute("""SELECT d.id, d.name
                   FROM doctor d 
                   JOIN department ON d.department_id = department.id
                   WHERE department.dept_name = 'Surgery'; """)

    print("ID        Name")
    for a in cur.fetchall():
        print(f"{a[0]:<9}{a[1]}")

    print()

    #changed, JOINS uses the INTEGER ids
    cur.execute("""SELECT d.name, dep.dept_name, b.name
                FROM doctor d
                JOIN department dep ON d.department_id = dep.id
                JOIN building b ON dep.building_id = b.id;""")
    
    print("Name     dept_name           building")
    for row in cur.fetchall():
        print(f"{row[0]:<9}{row[1]:<20}{row[2]}")

    print()

    #parameterized query help ur database against sql injection
    #Changed: the id is a number now, so convert the typed text with int()
    patient_id = int(input("Enter a patient_id: "))
    cur.execute(
         "SELECT *FROM patient WHERE id= %s",
         (patient_id,)
         )
    patients = cur.fetchall()
    if patients:
         for row in patients:
             print(row)
    else:
         print("Patient not found!")
         

    print()

    #INSERT
    #Changed: no id(the database makes it), old code goes in patient_code
    # cur.execute(
    #    "INSERT INTO patient(patient_code, first_name, last_name, contact) "
    #     "VALUES(%s, %s, %s, %s)",
    #    ('270812', 'Tanile', 'Samuels', '+905389741564')
    # )

    # #proof checking
    # cur.execute("SELECT *FROM patient;")
    # for row in cur.fetchall():
    #     print(row)
    
    print()
    #UPDATE
    #Changed: id = 1 (a number), not '1' a VARCHAR
    cur.execute(
        "UPDATE duty SET start_time = '09:00:00', end_time = '17:30:00' WHERE id = 1; "
    )
    conn.commit()
    print('duty updated')

        #proof checking 
    cur.execute("SELECT *FROM duty;")
    for row in cur.fetchall():
                print(row)

    print()
    #DELETE 
    #Changed: appointment ids are numbers now (1 = Denis' appointment)
    cur.execute(
        "DELETE FROM appointment WHERE id = 1;"
    )
    conn.commit()
    print("appointment deleted")

    #proof checking
    cur.execute("SELECT *FROM appointment;")
    for row in cur.fetchall():
        print(row)

    #Changed new block, catches letters typed instead of a number
except ValueError:
    print("Please enter a number for the id.")
    if conn:
         conn.rollback()

except psycopg2.Error as error:
    print("Error in database:", error)
    if conn:
         conn.rollback()

finally:
    if cur:
        cur.close()
    if conn:
        conn.close()
    print("Connection successfully closed!")  