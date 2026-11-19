# Designed with https://visualtkinter.com - paste this file into File > Import there to edit it visually
import asyncio, time
import tkinter as tk
from tkinter import filedialog
from tkinterdnd2 import DND_FILES, TkinterDnD
import socket
import struct
import os
from pathlib import Path
import clientAuthentication as ca
from async_tkinter_loop import async_handler, async_mainloop

# Creates main Client window
class Client:
    def __init__(self, root):
        global skt 
        skt = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.root = root
        root.title("Client3004")
        root.geometry("640x400")
        root.update_idletasks()
        root.geometry(
            f"+{(root.winfo_screenwidth() - 260) // 2}"
            f"+{(root.winfo_screenheight() - 210) // 2}"
        )

    # Opens log-in window
    async def open_login(self):
        return Login(self.root)

# Log-in window, collects and sends variables to on_button_login
class Login:
    def __init__(self, master):
        root = tk.Toplevel(master)
        self.root = root
        root.title("Login")
        root.geometry("260x210")
        root.update_idletasks()
        root.geometry(
            f"+{(root.winfo_screenwidth() - 260) // 2}"
            f"+{(root.winfo_screenheight() - 210) // 2}"
        )

        self.field_serverIP_var = tk.StringVar()
        self.field_user_var = tk.StringVar()
        self.field_psswd_var = tk.StringVar()

        self.field_serverIP = tk.Entry(root, textvariable=self.field_serverIP_var)
        self.field_serverIP.place(x=100, y=10, width=150, height=28)

        self.label_serverIP = tk.Label(root, text="Server IP")
        self.label_serverIP.place(x=10, y=10, width=80, height=30)

        self.field_user = tk.Entry(root, textvariable=self.field_user_var)
        self.field_user.place(x=100, y=51, width=150, height=28)

        self.label_user = tk.Label(root, text="Username")
        self.label_user.place(x=10, y=50, width=80, height=30)

        self.field_psswd = tk.Entry(root, textvariable=self.field_psswd_var)
        self.field_psswd.place(x=100, y=90, width=150, height=28)

        self.label_psswd = tk.Label(root, text="Password")
        self.label_psswd.place(x=10, y=88, width=80, height=30)

        self.labe_error = tk.Label(root, text="", fg="#ff0000")
        self.labe_error.place(x=10, y=130, width=240, height=30)

        self.button_login = tk.Button(root, text="Login", command=self.on_button_login)
        self.button_login.place(x=10, y=170, width=240, height=30)

    def on_button_login(self):
        '''
        Process: take the inputted user data, sends the file name, the file size, and the serialized data, and then send it through the socket to the server. Server returns authentification
        '''
        print("Logging in...")
        host = self.field_serverIP_var.get()
        port = 7400
        skt.connect((host, port))
        
        userData = ca.serializeData(ca.packageUserData(self.field_user_var.get(), self.field_psswd_var.get()))

        while True:

            # Send the name, then the size, and finally the file
            skt.sendall(userData.encode("utf-8"))
            print("File name sent!")
            
            file_size = os.path.getsize(userData)
            skt.sendall(struct.pack("<Q", file_size))
            print("File size sent!")

            with open(userData, "rb") as userDataFile:
                skt.sendfile(userDataFile)
            print("File sent!")

            # Receive authentication response
            accepted = skt.recv(1024).decode("utf-8")

            if accepted == "True":
                print("Login successful!")
                self.logged_in()
                break
            else:
                self.update_error("Authentification failed, try again")
                return

    # Disable the log-in button once logged in
    def logged_in(self):
        self.button_login.destroy()
        self.label_logged_in = tk.Label(self.root, text="Logged In", bg="#808080")
        self.label_logged_in.place(x=10, y=170, width=240, height=30)
        return Menu(self.root)

    # If unable to log in, display an error
    def update_error(self, error):
        self.labe_error = tk.Label(self.root, text=error, fg="#ff0000")
        self.labe_error.place(x=10, y=130, width=240, height=30)

# Menu window, provides the Client with options to interact with the Server
class Menu:
    def __init__(self, master):
        root = tk.Toplevel(master)
        self.root = root
        root.title("Menu")
        root.geometry("360x310")
        root.update_idletasks()
        root.geometry(
            f"+{(root.winfo_screenwidth() - 360) // 2}"
            f"+{(root.winfo_screenheight() - 310) // 2}"
        )

        self.button_upload = tk.Button(root, text="Upload File", command=self.on_button_upload)
        self.button_upload.place(x=40, y=40, width=120, height=50)

        self.button_download = tk.Button(root, text="Download File", command=self.on_button_download)
        self.button_download.place(x=200, y=40, width=120, height=50)

        self.button_delete_file = tk.Button(root, text="Delete File", command=self.on_button_delete_file)
        self.button_delete_file.place(x=200, y=130, width=120, height=50)

        self.button_view_dir = tk.Button(root, text="View Directories", command=self.on_button_view_dir)
        self.button_view_dir.place(x=40, y=130, width=120, height=50)

        self.button_create_folder = tk.Button(root, text="Create Subfolder", command=self.on_button_create_folder)
        self.button_create_folder.place(x=40, y=220, width=120, height=50)

        self.button_delete_folder = tk.Button(root, text="Delete Subfolder", command=self.on_button_delete_folder)
        self.button_delete_folder.place(x=200, y=220, width=120, height=50)

    # Send upload command with the file name, then the file size and finally the file itself
    def on_button_upload(self):
        path = filedialog.askopenfilename()
        if not path:
            return  # they cancelled
        fileName = Path(path).name

        skt.sendall(f"upload@{fileName}\n".encode("utf-8"))
        print("File name sent!")
        
        fileSize = os.path.getsize(fileName)
        skt.sendall(struct.pack("<Q", fileSize))
        print("File size sent!")

        with open(fileName, "rb") as f:
            skt.sendfile(f)

        # After sending file, wait to see if prompted to override
        msg = skt.recv(1024).decode("utf-8")

        if msg == "override":
            # Ask user if they want to override
            entry = TextEntry(self.root, "(Y/N) Override file?")
            self.root.wait_window(entry.root)
            override = entry.result
            if override == "Y":
                skt.sendall("Y".encode("utf-8"))
                print(f"{fileName} sent!")
            else:
                print("File not overriden")
        else: 
            print(f"{fileName} sent!")

        return

    # Send download command with requested file, then receive the file size and the file itself
    def on_button_download(self):
        entry = TextEntry(self.root, "Download what file?")
        self.root.wait_window(entry.root)

        fileName = entry.result

        skt.sendall(f"download@{fileName}\n".encode("utf-8"))

        # Check if the file exists, if yes then download, if no then error
        exists = skt.recv(4).decode("utf-8")

        if exists == "True":
            rawSize = b""
            while len(rawSize) < 8:
                chunk = skt.recv(8 - len(rawSize))
                if not chunk:
                    raise ConnectionError("Connection closed before receiving size")
                print("sizing")
                rawSize += chunk
                print(rawSize)
            fileSize = struct.unpack("<Q", rawSize)[0]

            received = 0
            with open(fileName, "wb") as f:
                while received < fileSize:
                    fileDataChunk = skt.recv(min(1024, fileSize - received))
                    if not fileDataChunk:
                        break
                    print
                    f.write(fileDataChunk)
                    received += len(fileDataChunk)
            print(f"{fileName} downloaded!")

        else:
            print(f"{fileName} does not exist within the server")
        
        return

    # Deletes the requested file from server directory
    def on_button_delete_file(self):
        entry = TextEntry(self.root, "Delete what file?")
        self.root.wait_window(entry.root)

        user_input = entry.result

        skt.sendall(f"delete@{user_input}\n".encode("utf-8"))

        print(skt.recv(1024).decode("utf-8))"))

    # Prints the directory to the terminal
    def on_button_view_dir(self):
        skt.sendall("dir\n".encode("utf-8"))

        msg = skt.recv(1024).decode("utf-8")
        print(msg)
        print("Directory Received")

    # Creates a folder with the requested name in the server directory
    def on_button_create_folder(self):
        entry = TextEntry(self.root, "What is the folder name?")
        self.root.wait_window(entry.root)

        user_input = entry.result

        skt.sendall(f"subfolder@create@{user_input}\n".encode("utf-8"))

        msg = skt.recv(1024).decode("utf-8")
        print(msg)

    # Deletes a folder with the requested name in the server directory
    def on_button_delete_folder(self):
        entry = TextEntry(self.root, "Delete what folder?")
        self.root.wait_window(entry.root)

        user_input = entry.result

        skt.sendall(f"subfolder@delete@{user_input}\n".encode("utf-8"))

        msg = skt.recv(1024).decode("utf-8")
        print(msg)

# Text entry window that stores the entry in a string and returns the results once the Confirm button is pressed
class TextEntry:
    def __init__(self, master, title = "Text Entry"):
        root = tk.Toplevel(master)
        self.root = root
        root.title(title)
        root.geometry("240x120")

        self.text_input = tk.StringVar()

        self.entry_text = tk.Entry(root, textvariable=self.text_input)
        self.entry_text.place(x=0, y=0, width=240, height=90)

        self.button_confirm = tk.Button(root, text="Confirm", command=self.on_button_confirm)
        self.button_confirm.place(x=0, y=90, width=240, height=30)

    def on_button_confirm(self):
        self.result = self.text_input.get()
        self.root.destroy()
