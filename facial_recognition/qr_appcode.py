import qrcode
from PIL import Image, ImageTk
import tkinter as tk
import requests

# Function to generate and display QR code in Tkinter
def generate_qr(data):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill="black", back_color="white")
    img.save("qrcode_temp.png")

    img = Image.open("qrcode_temp.png")
    img = img.resize((250, 250))  # Resize to fit Tkinter window
    tk_img = ImageTk.PhotoImage(img)

    qr_label.config(image=tk_img)
    qr_label.image = tk_img  # Keep reference to avoid garbage collection

# Function to retrieve the Ngrok public URL and update the label
def get_ngrok_url():
    try:
        response = requests.get('http://localhost:4040/api/tunnels')
        if response.status_code == 200:
            data = response.json()
            url = data['tunnels'][0]['public_url'] if data['tunnels'] else None
            forwarding_label.config(text=f"Ngrok URL: {url}" if url else "Ngrok URL: Not Found")
            if url:
                generate_qr(url)
        else:
            forwarding_label.config(text="Ngrok URL: Error retrieving")
    except Exception as e:
        forwarding_label.config(text=f"Ngrok URL: Error: {str(e)}")

# Function to center the window on the screen
def center_window(window, width=400, height=500):
    # Get screen width and height
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    
    # Calculate the position for the window to be centered
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    
    # Set the dimensions and position of the window
    window.geometry(f'{width}x{height}+{x}+{y}')

# Create the Tkinter window
root = tk.Tk()
root.title("QR Code and Ngrok URL")

# Set the window size and center it on the screen
center_window(root, 400, 500)

# Create a button to retrieve the Ngrok URL
ngrok_button = tk.Button(root, text="Get Ngrok URL", command=get_ngrok_url)
ngrok_button.pack(pady=10)

# Create a label to display the Ngrok URL
forwarding_label = tk.Label(root, text="Ngrok URL: Not Retrieved Yet")
forwarding_label.pack(pady=10)

# Create a label to display the QR code
qr_label = tk.Label(root)
qr_label.pack(pady=10)

# Run the Tkinter event loop
root.mainloop()
