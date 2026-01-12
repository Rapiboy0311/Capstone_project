#! /usr/bin/python

# Import the necessary packages
from imutils import paths
import face_recognition
import pickle
import cv2
import os
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import mysql.connector
from tkinter import messagebox
from picamera import PiCamera
from picamera.array import PiRGBArray
from Crypto.Cipher import AES
import os
import base64

# MySQL connection setup
mydb = mysql.connector.connect(
    host="localhost",
    user="capstone2",
    password="capstone2024",
    database="datalogger"
)

# Create a cursor object
cursor = mydb.cursor()

# Key management
def generate_key():
    return os.urandom(32)  # Generate a new AES key

def encrypt_data(data, key):
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(data.encode())
    return base64.b64encode(cipher.nonce + tag + ciphertext).decode('utf-8')

def decrypt_data(enc_data, key):
    enc_data = base64.b64decode(enc_data.encode('utf-8'))
    nonce, tag, ciphertext = enc_data[:16], enc_data[16:32], enc_data[32:]
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext, tag).decode('utf-8')

def create_table(section, year, program):
    table_name = f"{program.replace(' ', '_')}_Section{year}{section}"  # Use program name in table name
    columns_definition = """
    id VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    age VARCHAR(255) NOT NULL,
    program VARCHAR(255) NOT NULL,
    year VARCHAR(255) NOT NULL,  -- Added year column here
    PRIMARY KEY (id)
    """
    
    create_table_query = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_definition});"
    cursor.execute(create_table_query)

def create_student_table():
    # Create a universal table to store student data
    create_table_query = """
    CREATE TABLE IF NOT EXISTS Student (
        id VARCHAR(255) NOT NULL,
        name VARCHAR(255) NOT NULL,
        age VARCHAR(255) NOT NULL,
        year VARCHAR(255) NOT NULL,
        section VARCHAR(255) NOT NULL,
        program VARCHAR(255) NOT NULL,
        PRIMARY KEY (id)
    );
    """
    cursor.execute(create_table_query)

def Start():
    name = student_name_entry.get()
    year = Section.get()  # Get the selected year
    section = Section1.get()  # Get the selected section
    
    # Get student ID and age from entries
    student_id = student_id_entry.get()
    try:
        student_age = int(student_age_entry.get())
    except ValueError:
        messagebox.showerror("Input Error", "Age must be an integer.")
        return

    program = program_combo.get()  # Get the selected program
    
    # Create tables
    create_table(section, year, program)  # Pass year to create_table
    create_student_table()  # Ensure the Student table is created
    
    # Create directory for images
    file_path = Path(f"dataset/Students/{program.replace(' ', '_')}/Section{year}{section}/{name}")
    if not file_path.exists():
        os.makedirs(file_path)

    # Capture images
    cam = PiCamera()
    cam.resolution = (512, 304)
    cam.framerate = 10
    rawCapture = PiRGBArray(cam, size=(512, 304))
        
    img_counter = 0

    while True:
        for frame in cam.capture_continuous(rawCapture, format="bgr", use_video_port=True):
            image = frame.array
            cv2.imshow("Press Space to take a photo", image)
            rawCapture.truncate(0)
        
            k = cv2.waitKey(1)
            rawCapture.truncate(0)
            if k % 256 == 27:  # ESC pressed
                break
            elif k % 256 == 32:  # SPACE pressed
                img_name = f"{file_path}/image_{img_counter}.jpg"  # Update image path
                cv2.imwrite(img_name, image)
                print(f"{img_name} written!")
                img_counter += 1
                
        if k % 256 == 27:
            print("Escape hit, closing...")
            break

    cv2.destroyAllWindows()

    # Insert student data into the database
    insert_student_data(student_id, name, student_age, year, section, program)

def insert_student_data(student_id, student_name, student_age, year, section, program):
    # Update table name using year and section
    table_name = f"{program.replace(' ', '_')}_Section{year}{section}"
    
    # Encrypt each piece of data
    key = b'your_32_byte_key_here'  # Ensure this key is kept secure and consistent
    encrypted_id = encrypt_data(student_id, key)
    encrypted_name = encrypt_data(student_name, key)
    encrypted_age = encrypt_data(str(student_age), key)
    encrypted_year = encrypt_data(year, key)
    encrypted_section = encrypt_data(section, key)
    encrypted_program = encrypt_data(program, key)

    # Insert into section-specific table
    insert_data_query_section = f"INSERT INTO {table_name} (id, name, age, program, year) VALUES (%s, %s, %s, %s, %s)"
    values = (encrypted_id, encrypted_name, encrypted_age, encrypted_program, encrypted_year)
    
    # Insert into the Student table
    insert_data_query_student = "INSERT INTO Student (id, name, program, year, section, age) VALUES (%s, %s, %s, %s, %s, %s)"
    values_student = (encrypted_id, encrypted_name, encrypted_program, encrypted_year, encrypted_section, encrypted_age)
    
    try:
        # Insert into section-specific table
        cursor.execute(insert_data_query_section, values)
        
        # Insert into the universal Student table
        cursor.execute(insert_data_query_student, values_student)
        
        # Commit the transaction
        mydb.commit()
        
        messagebox.showinfo("Success", f"Data inserted: ID={student_id}, Name={student_name}, Age={student_age}, Program={program}, Year={year}, Section={section}")
        clear_fields()
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Error inserting data: {err}")

def Train():
    progress_window = tk.Toplevel(window)
    progress_window.title("Training Progress")
    progress_window.geometry("300x100")
    
    progress_bar = ttk.Progressbar(progress_window, orient="horizontal", length=250, mode="determinate")
    progress_bar.pack(pady=20)
    
    section = Section.get()
    section1 = Section1.get()
    program = program_combo.get()  # Get the selected program
    print("[INFO] start processing faces...")
    imagePaths = list(paths.list_images(f"dataset/Students/{program.replace(' ', '_')}/Section{section}{section1}"))
    
    progress_bar["maximum"] = len(imagePaths)
    
    knownEncodings = []
    knownNames = []
    knownIDs = []  # List to store IDs

    for (i, imagePath) in enumerate(imagePaths):
        print("[INFO] processing image {}/{}".format(i + 1, len(imagePaths)))
        name = imagePath.split(os.path.sep)[-2]
        
        # Assuming the ID is part of the filename, e.g., "12345_name.jpg"
        student_id = os.path.basename(imagePath).split('.')[0]  # Modify as needed to match your filename structure
        
        image = cv2.imread(imagePath)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        boxes = face_recognition.face_locations(rgb, model="hog")
        encodings = face_recognition.face_encodings(rgb, boxes)

        for encoding in encodings:
            knownEncodings.append(encoding)
            knownNames.append(name)
            knownIDs.append(student_id)  # Store the ID alongside the encoding
        
        progress_bar["value"] = i + 1
        progress_window.update_idletasks()

    print("[INFO] serializing encodings...")
    data = {
        "encodings": knownEncodings,
        "names": knownNames,
        "ids": knownIDs  # Include IDs in the serialized data
    }
    f = open(f"Trainedpickle/{program.replace(' ', '_')}_{section}_{section1}.pickle", "wb")
    f.write(pickle.dumps(data))
    f.close()
    
    progress_window.destroy()
    messagebox.showinfo("Success", "Training Completed!")

def clear_fields():
    student_id_entry.delete(0, tk.END)
    student_name_entry.delete(0, tk.END)
    student_age_entry.delete(0, tk.END)

# Create the main window
window = tk.Tk()
window.title('Face Recognition and Student Database')
window.geometry('500x600')

# Face Recognition Section
tk.Label(window, text="Face Recognition", font=("Helvetica", 16)).pack(pady=10)

tk.Label(window, text="Student Name:").pack()
student_name_entry = tk.Entry(window)
student_name_entry.pack()

tk.Label(window, text="Select Year:").pack()
Section = ttk.Combobox(window, values=["1", "2", "3", "4"])
Section.pack()

tk.Label(window, text="Select Section:").pack()
Section1 = ttk.Combobox(window, values=["A", "B", "C", "D"])
Section1.pack()

tk.Label(window, text="Student ID:").pack()
student_id_entry = tk.Entry(window)
student_id_entry.pack()

tk.Label(window, text="Student Age:").pack()
student_age_entry = tk.Entry(window)
student_age_entry.pack()

tk.Label(window, text="Select Program:").pack()
program_combo = ttk.Combobox(window, values=["Information Technology", "Information Systems"])
program_combo.pack()

# Buttons
tk.Button(window, text="Start Capture", command=Start).pack(pady=5)
tk.Button(window, text="Train Model", command=Train).pack(pady=5)

# Start the main loop
create_student_table()  # Ensure the Student table is created at the start
window.mainloop()
