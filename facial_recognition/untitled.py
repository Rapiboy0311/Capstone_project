#! /usr/bin/python

# import the necessary packages
from imutils.video import VideoStream
from imutils.video import FPS
import face_recognition
import imutils
import pickle
import time
import cv2
import mysql.connector
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
import subprocess
import os
from PIL import Image, ImageTk
import datetime
import sys
from openpyxl import Workbook
global dates
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import base64
import hashlib
import xml.etree.ElementTree as ET
import csv

ngrok_process = None

def start_node_app():
    command = ['node', '/home/capstone2/myexpressapp/app.js']
    
    try:
        subprocess.Popen(command)  # Start the Node.js application
        print("[INFO] Node.js application started.")
    except Exception as e:
        print(f"[ERROR] Failed to start Node.js application: {str(e)}")

def start_ngrok():
    """Start the Ngrok process."""
    global ngrok_process  # Use global declaration for the ngrok_process variable
    command = ['ngrok', 'http', '3000']

    try:
        # Start the Ngrok process
        ngrok_process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("[INFO] Ngrok started.")

        # Wait for Ngrok to initialize (adjust if necessary)
        time.sleep(5)

    except Exception as e:
        print(f"[ERROR] Failed to start Ngrok: {str(e)}")

def close_ngrok():
    global ngrok_process
    if ngrok_process is not None:
        ngrok_process.terminate()  # Terminate the Ngrok process
        ngrok_process = None  # Set to None after closing
        print("[INFO] ngrok stopped.")
        forwarding_label.config(text="Ngrok URL: Stopped")
    else:
        print("[INFO] No Ngrok process is running.")


# Call the function to start the Node.js application
start_node_app()
# Start ngrok to tunnel port 3000
start_ngrok()
# Connect to the MySQL database
mydb = mysql.connector.connect(
    host="127.0.0.1",
    user="capstone2",
    password="capstone2024",
    database="datalogger"
)
# Initialize the video stream as None initially
vs = None
fps = None

current_datetime = datetime.datetime.now()
dates = current_datetime.strftime("%H:%M:%S %Y-%m-%d")

# Example string to generate the AES key and IV
key_string = "7fe60a4cf2c85ae1df4e89559ce215b0b9b1b47402e2a6a6b869fd25832c50d3"
iv_string = "7fe60a4cf2c85ae1df4e89559ce215b0"

# Create AES key (32 bytes for AES-256, using SHA-256 hash of the string)
aes_key = hashlib.sha256(key_string.encode()).digest()  # This gives us a 32-byte key for AES-256

# Create IV (16 bytes, we take the first 16 bytes or hash it to ensure it's 16 bytes)
iv = hashlib.md5(iv_string.encode()).digest()  # MD5 gives us 16 bytes for the IV

# Print out the key and IV in hexadecimal for confirmation
print(f"AES Key (Hex): {aes_key.hex()}")
print(f"IV (Hex): {iv.hex()}")

# Encrypting data
def encrypt_data(data, aes_key, iv):
    cipher = AES.new(aes_key, AES.MODE_CBC, iv)
    ct_bytes = cipher.encrypt(pad(data.encode(), AES.block_size))
    iv_encoded = base64.b64encode(iv).decode('utf-8')
    ct_encoded = base64.b64encode(ct_bytes).decode('utf-8')
    return iv_encoded, ct_encoded

# Decrypting data
def decrypt_data(iv, ct, aes_key):
    iv = base64.b64decode(iv)
    ct = base64.b64decode(ct)
    cipher = AES.new(aes_key, AES.MODE_CBC, iv)
    pt = unpad(cipher.decrypt(ct), AES.block_size)
    return pt.decode()


def facial():
    global currentname, vs, fps
    currentname = "unknown"
    encodingsP = "Trainedpickle/Trained.pickle"

    # Check if the encoding file exists
    if not os.path.exists(encodingsP):
        messagebox.showerror("File Not Found", f"Encoding file for section is not found.")
        return

    print("[INFO] loading encodings + face detector...")
    data = pickle.loads(open(encodingsP, "rb").read())

    # Start video stream
    vs = VideoStream(src=0, framerate=10).start()
    time.sleep(2.0)
    
    # Initialize FPS counter
    fps = FPS().start()

    def update_frame():
        global currentname, vs, fps
        
        currentname = "unknown"
        
        if vs is None:
            return  # Stop updating if video stream is closed

        frame = vs.read()
        frame = imutils.resize(frame, width=300)
        boxes = face_recognition.face_locations(frame)
        encodings = face_recognition.face_encodings(frame, boxes)
        names = []

        for encoding in encodings:
            matches = face_recognition.compare_faces(data["encodings"], encoding)
            name = "Unknown"
            student_id = None  # Initialize student ID

            if True in matches:
                matchedIdxs = [i for (i, b) in enumerate(matches) if b]
                counts = {}

                for i in matchedIdxs:
                    
                    student_id = data["ids"][i]  # Get the student ID
                    counts[student_id] = counts.get(name, 0) + 1

                student_id = max(counts, key=counts.get)

                if currentname != student_id:
                    currentname = student_id
                    current_datetime = datetime.datetime.now()

                    idx = data["ids"].index(student_id)
                    name = data["names"][idx]
                    currentname = name
                
                    # Separate time and date
                    formatted_time = current_datetime.strftime("%H:%M:%S")
                    formatted_date = current_datetime.strftime("%Y-%m-%d")

                    # Encrypt name, date, and time before storing
                    iv_name, encrypted_name = encrypt_data(currentname, aes_key, iv)
                    iv_date, encrypted_date = encrypt_data(formatted_date, aes_key, iv)
                    iv_time, encrypted_time = encrypt_data(formatted_time, aes_key, iv)

                    # Convert to base64 for storage in the database
                    iv_name_base64 = base64.b64encode(iv_name.encode()).decode('utf-8')
                    iv_date_base64 = base64.b64encode(iv_date.encode()).decode('utf-8')
                    iv_time_base64 = base64.b64encode(iv_time.encode()).decode('utf-8')
                    encrypted_name_base64 = base64.b64encode(encrypted_name.encode()).decode('utf-8')
                    encrypted_date_base64 = base64.b64encode(encrypted_date.encode()).decode('utf-8')
                    encrypted_time_base64 = base64.b64encode(encrypted_time.encode()).decode('utf-8')

                    # Database insertion with student_id
                    table_name = f"{current_datetime.strftime('%Y_%m_%d')}"

                    # Encrypt year_section and program
                    if student_id is not None:
                        idx = data["ids"].index(student_id)  # Find the index of the student ID
                        year_section = data["year_sections"][idx]  # Get the year_section for this student
                        program = data["programs"][idx]  # Get the program for this student

                        # If year_section and program are lists, convert them to strings
                        year_section_str = ", ".join(year_section) if isinstance(year_section, list) else year_section
                        program_str = ", ".join(program) if isinstance(program, list) else program

                        iv_year_section, encrypted_year_section = encrypt_data(year_section_str, aes_key, iv)
                        iv_program, encrypted_program = encrypt_data(program_str, aes_key, iv)

                        # Convert year_section and program to base64
                        iv_year_section_base64 = base64.b64encode(iv_year_section.encode()).decode('utf-8')
                        encrypted_year_section_base64 = base64.b64encode(encrypted_year_section.encode()).decode('utf-8')
                        iv_program_base64 = base64.b64encode(iv_program.encode()).decode('utf-8')
                        encrypted_program_base64 = base64.b64encode(encrypted_program.encode()).decode('utf-8')

                    # Try creating the table in MySQL
                    try:
                        mycursor = mydb.cursor()
                        create_table_sql = f"""
                        CREATE TABLE IF NOT EXISTS {table_name} (
                            student_id VARCHAR(255) PRIMARY KEY,
                            name BLOB NOT NULL,
                            date BLOB NOT NULL,
                            time BLOB NOT NULL,
                            name_iv TEXT NOT NULL,
                            date_iv TEXT NOT NULL,
                            time_iv TEXT NOT NULL,
                            year_section BLOB NOT NULL,
                            program BLOB NOT NULL,
                            year_section_iv TEXT NOT NULL,
                            program_iv TEXT NOT NULL
                        );
                        """
                        mycursor.execute(create_table_sql)
                        mydb.commit()
                        print(f"Table '{table_name}' is ready for data insertion.")
                    except mysql.connector.Error as err:
                        print(f"Error creating table: {err}")

                    # Insert data into the database
                    try:
                        sql = f"""
                        INSERT INTO {table_name} (student_id, name, date, time, name_iv, date_iv, time_iv, year_section, program, year_section_iv, program_iv)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        val = (student_id, encrypted_name_base64, encrypted_date_base64, encrypted_time_base64,
                               iv_name_base64, iv_date_base64, iv_time_base64, 
                               encrypted_year_section_base64, encrypted_program_base64, iv_year_section_base64, iv_program_base64)
                        mycursor.execute(sql, val)
                        mydb.commit()
                        print(mycursor.rowcount, "record inserted.")
                    except mysql.connector.Error as err:
                        print(f"Error inserting data: {err}")

                    # Cleanup - delete duplicate records
                    try:
                        mycursor.execute("""
                            DELETE FROM Students
                            WHERE student_id NOT IN (
                                SELECT MIN(student_id)
                                FROM Students
                                GROUP BY student_id
                            )
                        """)
                        mydb.commit()
                    except mysql.connector.Error as err:
                        print(f"Error deleting duplicates: {err}")

            names.append(name)

        # Draw boxes and labels on the frame
        for ((top, right, bottom, left), name) in zip(boxes, names):
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 225), 2)
            y = bottom + 15 if bottom + 15 > -15 else bottom - 15
            cv2.putText(frame, name, (left, y), cv2.FONT_HERSHEY_SIMPLEX, .3, (0, 255, 255), 1)

        # Convert the frame to a format suitable for Tkinter
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(image)
        image = ImageTk.PhotoImage(image)

        # Update the image in the label
        video_label.config(image=image)
        video_label.image = image

        # Continue updating the frame every 10 ms
        video_label.after(20, update_frame)

    # Start updating the frame
    update_frame()



def fetch_and_decrypt_data_from_mysql():
    # MySQL connection details
    db_config = {
        "host": "localhost",
        "user": "capstone2",
        "password": "capstone2024",
        "database": "datalogger"
    }

    try:
        # Connect to MySQL
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        # Use the current date to create the dynamic table name
        current_date = datetime.datetime.now().strftime('%Y_%m_%d')  # e.g., '2024_11_17'
        table_name = f"{current_date}"  # Dynamic table name

        # SQL query to select from the dynamic table
        sql = f"SELECT student_id, name, date, time, name_iv, date_iv, time_iv, year_section, program, year_section_iv, program_iv FROM {table_name}"
        cursor.execute(sql)
        rows = cursor.fetchall()

        # Check the number of rows returned
        print(f"Number of students found: {len(rows)}")

        # Path to the XML file
        xml_dir = "/home/capstone2/myexpressapp/PUBLIC/xmldatacollection"
        os.makedirs(xml_dir, exist_ok=True)
        xml_filename = os.path.join(xml_dir, f"{current_date}.xml")

        if os.path.exists(xml_filename) and os.path.getsize(xml_filename) > 0:
            try:
                tree = ET.parse(xml_filename)
                root = tree.getroot()
            except ET.ParseError:
                print("Error: The XML file is corrupted or malformed. Creating a new file.")
                root = ET.Element("data_collection")
        else:
            # If the file doesn't exist or is empty, create a new root element
            print("File not found or empty. Creating a new XML file.")
            root = ET.Element("data_collection")

        if rows:
            # Create the new root element for the current date
            current_date_root = ET.Element(f"data_{current_date}")

            for row in rows:
                student_id, encrypted_name, encrypted_date, encrypted_time, name_iv, date_iv, time_iv, encrypted_year_section, encrypted_program, year_section_iv, program_iv = row

                # Debug: print the student_id
                print(f"Decrypting student {student_id}...")

                # Decrypt the values
                decrypted_name = decrypt_data(base64.b64decode(name_iv), base64.b64decode(encrypted_name), aes_key)
                decrypted_date = decrypt_data(base64.b64decode(date_iv), base64.b64decode(encrypted_date), aes_key)
                decrypted_time = decrypt_data(base64.b64decode(time_iv), base64.b64decode(encrypted_time), aes_key)
                decrypted_year_section = decrypt_data(base64.b64decode(year_section_iv), base64.b64decode(encrypted_year_section), aes_key)
                decrypted_program = decrypt_data(base64.b64decode(program_iv), base64.b64decode(encrypted_program), aes_key)

                # Create an XML element for each student
                student_element = ET.SubElement(current_date_root, "student")
                ET.SubElement(student_element, "student_id").text = str(student_id)
                ET.SubElement(student_element, "name").text = decrypted_name
                ET.SubElement(student_element, "date").text = decrypted_date
                ET.SubElement(student_element, "time").text = decrypted_time  # Adding time
                ET.SubElement(student_element, "year_section").text = decrypted_year_section
                ET.SubElement(student_element, "program").text = decrypted_program

            # Append the new date root to the existing XML root
            root.append(current_date_root)

            # Write the updated XML to the file
            tree = ET.ElementTree(root)
            tree.write(xml_filename, encoding="utf-8", xml_declaration=True)

            print(f"Decrypted data has been added to {xml_filename}.")
        else:
            print(f"No student data found in the table {table_name}.")

    except mysql.connector.Error as err:
        print(f"Error: {err}")

    finally:
        if conn:
            conn.close()




def reload_xml():
    # Fetch and decrypt the data from MySQL and reload the XML
    fetch_and_decrypt_data_from_mysql()
    messagebox.showinfo("Success", "XML file has been reloaded successfully!")



def fetch_and_decrypt_data():
    try:
        mycursor = mydb.cursor()
        table_name = f"{datetime.datetime.now().strftime('%Y_%m_%d')}"  # Use the current date-based table name
        sql = f"SELECT student_id, name, date, name_iv, date_iv FROM {table_name}"
        mycursor.execute(sql)
        rows = mycursor.fetchall()

        # Clear existing rows in Treeview
        for row in treeview.get_children():
            treeview.delete(row)

        if rows:  # Check if rows are returned
            # Decrypt and display data in Treeview
            for row in rows:
                student_id = row[0]
                encrypted_name = row[1]
                encrypted_date = row[2]
                name_iv = row[3]
                date_iv = row[4]

                # Decrypt the name and date using the stored IVs and the encrypted values
                decrypted_name = decrypt_data(base64.b64decode(name_iv), base64.b64decode(encrypted_name), aes_key)
                decrypted_date = decrypt_data(base64.b64decode(date_iv), base64.b64decode(encrypted_date), aes_key)

                # Insert the decrypted values into the Treeview
                treeview.insert("", "end", values=(student_id, decrypted_name, decrypted_date))
                treeview.configure(height=len(treeview.get_children()))
        else:
            print("No data found for today.")

    except mysql.connector.Error as err:
        print(f"Error fetching data: {err}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    
    # Call this function again after a delay (e.g., 5000 ms = 5 seconds)
    treeview.after(5000, fetch_and_decrypt_data)  # Auto-update every 5 seconds


def close_camera():
    global vs, fps
    if vs is not None:
        vs.stop()  # Stop the video stream
        fps.stop()
        vs = None  # Set vs to None to indicate the camera is closed
        print("[INFO] Camera stopped.")
        video_label.config(image='')  # Clear the video feed on the label

def facial_shotpi():
    script_path = 'headshots_picam.py'
    
    if os.path.exists(script_path):
        try:
            # Use sys.executable to ensure the correct Python interpreter is used
            subprocess.run([sys.executable, script_path], check=True)
            messagebox.showinfo("Success", f"File executed successfully:\n{script_path}")
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Execution Error", f"Failed to execute the file:\n{script_path}\n\nError: {str(e)}")
    else:
        messagebox.showerror("File Not Found", f"File not found:\n{script_path}")


def Send_gmail():
    script_path = 'send_gmail.py'
    
    if os.path.exists(script_path):
        try:
            # Use sys.executable to ensure the correct Python interpreter is used
            subprocess.run([sys.executable, script_path], check=True)
            messagebox.showinfo("Success", f"File executed successfully:\n{script_path}")
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Execution Error", f"Failed to execute the file:\n{script_path}\n\nError: {str(e)}")
    else:
        messagebox.showerror("File Not Found", f"File not found:\n{script_path}")

def openqrcode():
    script_path = 'qr_appcode.py'
    
    if os.path.exists(script_path):
        try:
            # Use sys.executable to ensure the correct Python interpreter is used
            subprocess.run([sys.executable, script_path], check=True)
            messagebox.showinfo("Success", f"File executed successfully:\n{script_path}")
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Execution Error", f"Failed to execute the file:\n{script_path}\n\nError: {str(e)}")
    else:
        messagebox.showerror("File Not Found", f"File not found:\n{script_path}")


def refresh_combobox():
    # Clear the current combobox list
    combobox['values'] = load_section_files()

    # Optionally set a default value if needed
    if combobox['values']:
        combobox.set(combobox['values'][0])
    else:
        combobox.set("No files found")


# Clean-up function to stop the video stream when the window is closed
def on_close():
    close_camera()  # Ensure the camera is stopped before closing
    window.destroy()
    mycursor = mydb.cursor()
    mycursor.execute("TRUNCATE Students")
    mydb.commit()

from openpyxl import Workbook  # Import the Workbook class

def save_database_to_file():
    mycursor = mydb.cursor()
    mycursor.execute("SELECT Student.id, Students.name, Students.date FROM Students INNER JOIN Student ON Students.name = Student.name")
    rows = mycursor.fetchall()
    if not rows:
        messagebox.showinfo("No Data", "No data available to save.")
        return

    # Prompt user for a file name
    global dates
    file_name = dates + ".xlsx"  # Specify your desired file name
    file_path = os.path.join("dataimported", file_name)

    # Create a Workbook
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Students Data"

    # Write the headers
    sheet.append(["ID", "Name", "Date"])  # Add headers for the columns

    # Write the data rows
    for row in rows:
        sheet.append(row)

    # Save the workbook to the specified path
    workbook.save(file_path)

    messagebox.showinfo("Success", f"Data successfully saved to {file_path}.")



def delete_all_records():
    current_datetime = datetime.datetime.now()
    table_name = f"{current_datetime.strftime('%Y_%m_%d')}"
    mycursor = mydb.cursor()
    try:
        mycursor.execute(f"TRUNCATE {table_name}")
        mydb.commit()
        messagebox.showinfo("Success", "All records deleted successfully.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Failed to delete records: {err}")


# Initialize the Tkinter window
window = tk.Tk()
window.title('Face Recognition')
window.geometry('1024x600')
window.configure(bg='#f0f0f0')  # Light gray background

# Handle window closing properly
window.protocol("WM_DELETE_WINDOW", on_close)

# Create the Treeview widget
treeview = ttk.Treeview(window, columns=("Student ID", "Name", "Date"))
treeview.heading("#1", text="Student ID") 
treeview.heading("#2", text="Name") 
treeview.heading("#3", text="Date")

# Adjust the width of each column
treeview.column("#0", width=0)  # Adjust width of Student ID
treeview.column("#1", width=100)  # Adjust width of Full Name
treeview.column("#2", width=200)  # Adjust width of Enrollment Date
treeview.column("#2", width=200)

# Use place to position the Treeview widget
treeview.place(x=450, y=50, width=500, height=300)  # Adjust x, y, width, and height as needed

# Create a vertical scrollbar for the Treeview
scrollbar = tk.Scrollbar(window, orient="vertical", command=treeview.yview)
treeview.configure(yscrollcommand=scrollbar.set)
# Position the scrollbar
scrollbar.place(x=950, y=50, height=300)  # Adjust the position and height of the scrollbar

# Frame for video display
display_frame = tk.Frame(window, bg='#f0f0f0')
display_frame.place(x=80, y=60, width=300, height=250)  # Adjust size and position

# Label to display video frames
video_label = tk.Label(display_frame, bg='black')
video_label.place(x=0, y=0, width=300, height=250)  # Adjust size and position

# Frame for control buttons and ComboBox
control_frame = tk.Frame(window, bg='#f0f0f0')
control_frame.place(x=20, y=400, width=900, height=100)  # Adjust position and size

# Buttons for various actions
refresh_button = tk.Button(control_frame, text="Refresh", command=refresh_combobox, font=('Arial', 12), bg='#cce7ff')
refresh_button.place(x=10, y=10, width=100, height=40)  # Adjust position

start_button = tk.Button(control_frame, text="Start Face Recognition", command=facial, font=('Arial', 12), bg='#cce7ff')
start_button.place(x=120, y=10, width=180, height=40)  # Adjust position

register_button = tk.Button(control_frame, text="Register", command=facial_shotpi, font=('Arial', 12), bg='#cce7ff')
register_button.place(x=320, y=10, width=100, height=40)  # Adjust position

close_camera_button = tk.Button(control_frame, text="Close Camera", command=close_camera, font=('Arial', 12), bg='#ff9999')
close_camera_button.place(x=430, y=10, width=120, height=40)  # Adjust position

close_ngrok_button = tk.Button(control_frame, text="Close Ngrok", command=close_ngrok, font=('Arial', 12), bg='#ff9999')
close_ngrok_button.place(x=560, y=10, width=120, height=40)  # Adjust position

qrcode_button = tk.Button(control_frame, text="URL QR Code", command=openqrcode, font=('Arial', 12), bg='#cce7ff')
qrcode_button.place(x=690, y=10, width=120, height=40)  # Adjust position

save_data_button = tk.Button(control_frame, text="Save Data", command=save_database_to_file, font=('Arial', 12), bg='#cce7ff')
save_data_button.place(x=10, y=60, width=100, height=40)  # Adjust position

send_data_button = tk.Button(control_frame, text="Send Data", command=Send_gmail, font=('Arial', 12), bg='#cce7ff')
send_data_button.place(x=120, y=60, width=100, height=40)  # Adjust position

delete_records_button = tk.Button(control_frame, text="Delete All Records", command=delete_all_records, font=('Arial', 12), bg='#ff9999')
delete_records_button.place(x=230, y=60, width=180, height=40)  # Adjust position

reload_button = tk.Button(control_frame, text="Reload XML", command=reload_xml, width=20, height=2)
reload_button.place(x=430, y=60, width=180, height=40)

# Call the function to fetch and decrypt data
fetch_and_decrypt_data()
fetch_and_decrypt_data_from_mysql()
# Run the Tkinter main loop
window.mainloop()
