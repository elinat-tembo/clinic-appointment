--step 1 clear the old tables 
--DROP TABLE IF EXISTS duty  CASCADE;
--DROP TABLE IF EXISTS record  CASCADE;
--DROP TABLE IF EXISTS appointment  CASCADE;
--DROP TABLE IF EXISTS payment  CASCADE;
--DROP TABLE IF EXISTS room  CASCADE;
--DROP TABLE IF EXISTS building  CASCADE;
--DROP TABLE IF EXISTS doctor  CASCADE;
--DROP TABLE IF EXISTS patient  CASCADE;
--DROP TABLE IF EXISTS department  CASCADE;


--step 2: Recreate tables 
CREATE TABLE building (
	id SERIAL PRIMARY KEY,
	name VARCHAR(30) NOT NULL
);

INSERT INTO building (name)
VALUES ('Main block'),('Children wing'),('Surgery'),('Outpatient block');

CREATE TABLE department(
	id SERIAL PRIMARY KEY,
	dept_code VARCHAR(20) UNIQUE,
	dept_name VARCHAR(30) NOT NULL,
	building_id INTEGER,
	FOREIGN KEY(building_id) REFERENCES building(id)
		ON DELETE SET NULL ON UPDATE CASCADE
);

INSERT INTO department(dept_code, dept_name, building_id)
VALUES('GM0101', 'General Medicine', 1),
      ('PD2121', 'Paediatrics', 2),
	  ('LB33', 'Laboratory', 1),
	  ('PH44', 'Pharmacy', 4),
	  ('GD55', 'Dermatology', 4),
	  ('SG66', 'Surgery', 3);
	  
CREATE TABLE patient(
	id SERIAL PRIMARY KEY,
	patient_code VARCHAR(20) UNIQUE,
	first_name VARCHAR(30) NOT NULL,
	last_name VARCHAR(30) NOT NULL,
	contact VARCHAR(15)
);

INSERT INTO patient(patient_code, first_name, last_name, contact)
VALUES('202401', 'Denis', 'Don', '+905411523390'),
      ('202501', 'Sandra', 'Batters', '+90541236700'),
	  ('211417', 'Jason', 'Smith', '+905367892312'),
	  ('260071', 'Darrel', 'Williams', '+905389217362');

CREATE TABLE doctor(
	id SERIAL PRIMARY KEY,
	name VARCHAR(20),
 	salary NUMERIC(8,2),
 	contact VARCHAR(20),
 	email VARCHAR(50),
 	department_id INTEGER,
	FOREIGN KEY(department_id) REFERENCES department(id)
		ON DELETE SET NULL ON UPDATE CASCADE
);

INSERT INTO doctor(name, salary, contact, email, department_id)
VALUES ('Sarah', 50000, '+905391053110', 'sarah1@gmail.com', 6),
       ('John', 30000, '+905395341521', 'john2@gmail.com', 2),
       ('Emily', 40000, '+905391150419', 'emily19@gmail.com', 5),
       ('Ruth', 50000, '+905392341210', 'ruth1@gmail.com', 1);

CREATE TABLE room(
	id SERIAL PRIMARY KEY,
	room_number VARCHAR(10) NOT NULL,
	building_id INTEGER,
	FOREIGN KEY(building_id) REFERENCES building(id)
		ON DELETE CASCADE ON UPDATE CASCADE
);

INSERT INTO room(room_number, building_id)
VALUES ('001', 1),
       ('002', 3),
       ('303', 2),
       ('401', 1);

CREATE TABLE duty(
	id SERIAL PRIMARY KEY,
	doctor_id INTEGER,
	duty_date DATE,
	start_time TIME,
	end_time TIME,
	FOREIGN KEY (doctor_id) REFERENCES doctor(id)
		ON DELETE CASCADE ON UPDATE CASCADE
);

INSERT INTO duty (doctor_id, duty_date, start_time, end_time)
VALUES(3, '2026-11-05', '08:00:00', '16:00:00'),
      (4, '2025-05-11', '09:00:00', '16:00:00'),
      (1, '2025-05-25', '08:00:00', '16:30:00'),
      (4, '2026-12-02', '08:00:00', '16:00:00'),
      (2, '2026-12-03', '09:00:00', '17:00:00');

CREATE TABLE appointment(
	id SERIAL PRIMARY KEY,
	patient_id INTEGER, 
	doctor_id INTEGER,
	appointment_date DATE, 
	appointment_time TIME,
  FOREIGN KEY (patient_id) REFERENCES patient(id)
  	ON DELETE CASCADE ON UPDATE CASCADE,  
  FOREIGN KEY (doctor_id) REFERENCES doctor(id)
  	ON DELETE CASCADE ON UPDATE CASCADE 
);

INSERT INTO appointment(patient_id, doctor_id, appointment_date, appointment_time)
VALUES(1, 3, '2026-11-05', '09:01:00'),
	   (2, 4, '2025-05-11', '11:05:00'),
	   (3, 1, '2026-12-02', '08:45:50'),
	   (4, 4, '2025-05-25', '10:02:01');

CREATE TABLE record(
	id SERIAL PRIMARY KEY,
    patient_id INTEGER,
    doctor_id INTEGER,
    prescription VARCHAR(100),
    diagnosis VARCHAR(100),
    record_date DATE,
    FOREIGN KEY (patient_id) REFERENCES patient(id)
		ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctor(id)
		ON DELETE CASCADE ON UPDATE CASCADE
);

INSERT INTO record(patient_id, doctor_id, prescription, diagnosis, record_date)
VALUES(1, 3, 'Cream','Acne', '2026-11-05'),
      (2, 4, 'Antibiotic', 'Ear infection', '2025-05-11'),
      (3, 1, 'Pain relief meds', 'Broken arm', '2025-05-25'),
      (4, 4, 'Ibuprofen','Headache', '2026-12-02');


CREATE TABLE payment(
	id SERIAL PRIMARY KEY,
	patient_id INTEGER,
	mode VARCHAR(30), 
	amount NUMERIC(8,2), 
	payment_date DATE,
	FOREIGN KEY (patient_id) REFERENCES patient(id)
		ON DELETE CASCADE ON UPDATE CASCADE
);

INSERT INTO payment(patient_id, mode, amount, payment_date)
VALUES(1, 'Online transfer', 2000, '2026-11-05'),
	  (2, 'Card payment', 1000, '2025-05-11'),
	  (3, 'Cash payment', 1500, '2025-05-25'),
	  (4, 'Cash payment', 1700, '2026-12-02');

SELECT *FROM payment; 

SELECT a.id, p.first_name, d.name 
AS doctor, a.appointment_date
FROM appointment a
JOIN patient p ON a.patient_id = p.id
JOIN doctor d ON a.doctor_id = d.id;

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public';