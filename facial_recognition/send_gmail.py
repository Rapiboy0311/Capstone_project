import tkinter as tk
from tkinter import messagebox
import mysql.connector
import yagmail
from openpyxl import Workbook
import os

# Database connection
conn = mysql.connector.connect(
    host="localhost",
    user="capstone2",
    password="capstone2024",
    database="datalogger"
)
cursor = conn.cursor()

# Fetch names and emails from the database
cursor.execute("SELECT username, gmail FROM teachers")
data = cursor.fetchall()
name_email_dict = {name: email for name, email in data}

# Set up the Yagmail configuration
yag = yagmail.SMTP('facial.recognition.attendance@gmail.com', 'khvl xwyw psmp zsct')

# Function to create Excel file with student records
def create_excel_file(student_name):
    # Execute the SQL query to fetch student data
    cursor.execute("SELECT Student.id, Students.name, Students.date FROM Students INNER JOIN Student ON Students.name = Student.name WHERE Students.name = %s", (student_name,))
    records = cursor.fetchall()
    
    # Define the file path
    file_path = f"{student_name}_attendance_records.xlsx"
    
    # Create the Excel workbook and add data
    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance Records"
    
    # Add headers
    ws.append(["Student ID", "Name", "Date"])
    
    # Add rows of data
    for record in records:
        ws.append(record)
    
    # Save the workbook
    wb.save(file_path)
    return file_path

# Function to send email with Excel file attached
def send_email():
    selected_name = name_var.get()
    recipient_email = name_email_dict.get(selected_name)

    if recipient_email:
        try:
            # Create the Excel file
            file_path = create_excel_file(selected_name)
            
            # Send the email with the Excel file attached
            yag.send(
                to=recipient_email,
                subject=f'Attendance Records for {selected_name}',
                contents=f"Hello,\n\nPlease find attached the attendance records for {selected_name}.",
                attachments=file_path
            )
            messagebox.showinfo("Success", f"Email with attachment sent to {recipient_email}")
            
            # Optionally, delete the file after sending
            os.remove(file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send email: {e}")
    else:
        messagebox.showwarning("Warning", "Select a valid name.")

# Tkinter setup
root = tk.Tk()
root.title("Send Attendance Email with Attachment")
root.geometry("400x250")

# Dropdown for selecting name
name_var = tk.StringVar(root)
name_var.set("Select Name")  # default value
name_dropdown = tk.OptionMenu(root, name_var, *name_email_dict.keys())
name_dropdown.pack(pady=20)

# Button to send email
send_button = tk.Button(root, text="Send Email", command=send_email)
send_button.pack(pady=10)

root.mainloop()

# Close database connection after Tkinter window is closed
conn.close()

