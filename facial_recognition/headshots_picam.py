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
from picamera import PiCamera
from picamera.array import PiRGBArray
import mysql.connector
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import base64
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from tkinter import messagebox


def Start():
    name = student_name_entry.get()
    year = Section.get()
    section = Section1.get()
    
    # Get student ID and age from entries
    student_id = student_id_entry.get()
    try:
        student_age = int(student_age_entry.get())
    except ValueError:
        messagebox.showerror("Input Error", "Age must be an integer.")
        return

    program = program_combo.get()  # Get the selected program
    
    
    # Assuming 'id' and 'name' are already defined in your code
    file_path = Path(f"dataset/Students/{program.replace(' ', '_')}/{year}_{section}/{student_id}/{name}")

    # Create the directory if it doesn't exist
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

            # Copy the image to ensure it's writable before modifying it
            image_copy = image.copy()

            # Display counter and instructions on the camera feed
            cv2.putText(image_copy, f"Photo {img_counter + 1}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2, cv2.LINE_AA)
            
            # Add instructions based on img_counter
            if img_counter == 4:
                cv2.putText(image_copy, "Turn your head slightly to the right.", (140, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
            elif img_counter == 8:
                cv2.putText(image_copy, "Turn your head slightly to the left.", (140, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
            elif img_counter == 12:
                cv2.putText(image_copy, "Turn your head slightly up.", (140, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
            elif img_counter == 16:
                cv2.putText(image_copy, "Turn your head slightly down.", (140, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)

            # Show the modified frame with instructions
            cv2.imshow("Press Space to take a photo", image_copy)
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

def Train():
    progress_window = tk.Toplevel(window)
    progress_window.title("Training Progress")
    progress_window.geometry("300x100")
    
    progress_bar = ttk.Progressbar(progress_window, orient="horizontal", length=250, mode="determinate")
    progress_bar.pack(pady=20)
    
    year = Section.get()
    section = Section1.get()
    program = program_combo.get()  # Get the selected program
    year_section = f"{year}_{section}"  # Combine year and section
    print(f"[INFO] Start processing faces for Year_Section: {year_section}, Program: {program}...")
    
    # Define dataset path
    dataset_path = f"dataset/Students/{program.replace(' ', '_')}/{year}_{section}"  # Adjust for spaces in program name
    imagePaths = list(paths.list_images(dataset_path))
    
    if not imagePaths:
        progress_window.destroy()
        messagebox.showwarning("Warning", "No images found in the specified section!")
        return
    
    progress_bar["maximum"] = len(imagePaths)
    
    # Initialize variables for new student data
    newEncodings = []
    newNames = []
    newIDs = []
    newYearSections = []  # Store the year_section for each encoding
    newPrograms = []  # Store the program for each encoding
    
    for (i, imagePath) in enumerate(imagePaths):
        print(f"[INFO] Processing image {i + 1}/{len(imagePaths)}")
        
        # Extract name, student_id, etc., based on the path structure
        path_parts = imagePath.split(os.path.sep)
        student_id = path_parts[-3]  # Assuming the student ID is in this position
        name = path_parts[-2]  # The name is one folder up from the image file
        
        image = cv2.imread(imagePath)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        boxes = face_recognition.face_locations(rgb, model="hog")
        encodings = face_recognition.face_encodings(rgb, boxes)

        for encoding in encodings:
            newEncodings.append(encoding)
            newNames.append(name)  # Add the student's name
            newIDs.append(student_id)  # Add the student ID
            newYearSections.append(year_section)  # Add the year_section
            newPrograms.append(program)  # Add the program
        
        progress_bar["value"] = i + 1
        progress_window.update_idletasks()

    # Load existing data (if any) from the pickle file
    existing_data = None
    if os.path.exists("Trainedpickle/Trained.pickle"):
        with open("Trainedpickle/Trained.pickle", "rb") as f:
            existing_data = pickle.load(f)

    # Append new data to existing data if it exists
    if existing_data:
        print("[INFO] Loading existing training data...")
        existingEncodings = existing_data.get("encodings", [])
        existingNames = existing_data.get("names", [])
        existingIDs = existing_data.get("ids", [])
        existingYearSections = existing_data.get("year_sections", [])
        existingPrograms = existing_data.get("programs", [])

        # Append the new data to the existing data
        existingEncodings.extend(newEncodings)
        existingNames.extend(newNames)
        existingIDs.extend(newIDs)
        existingYearSections.extend(newYearSections)
        existingPrograms.extend(newPrograms)

        # Update the data dictionary
        data = {
            "encodings": existingEncodings,
            "names": existingNames,
            "ids": existingIDs,
            "year_sections": existingYearSections,
            "programs": existingPrograms
        }
    else:
        # If there's no existing data, create a new data dictionary
        data = {
            "encodings": newEncodings,
            "names": newNames,
            "ids": newIDs,
            "year_sections": newYearSections,
            "programs": newPrograms
        }
    
    # Save the updated data to the pickle file
    os.makedirs("Trainedpickle", exist_ok=True)  # Ensure the directory exists
    with open("Trainedpickle/Trained.pickle", "wb") as f:
        f.write(pickle.dumps(data))
    
    progress_window.destroy()
    messagebox.showinfo("Success", "Training Completed!")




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
Section1 = ttk.Combobox(window, values=["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"])
Section1.pack()

tk.Label(window, text="Student ID:").pack()
student_id_entry = tk.Entry(window)
student_id_entry.pack()

tk.Label(window, text="Student Age:").pack()
student_age_entry = tk.Entry(window)
student_age_entry.pack()

tk.Label(window, text="Select Program:").pack()
program_combo = ttk.Combobox(window, values=["IT", "IS"])
program_combo.pack()

start_button = tk.Button(window, text="Start Registration", command=Start)
start_button.pack(pady=20)

train_button = tk.Button(window, text="Train Model", command=Train)
train_button.pack()

window.mainloop()
