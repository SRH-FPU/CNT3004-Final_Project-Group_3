# Designed with https://visualtkinter.com - paste this file into File > Import there to edit it visually
import asyncio, time
import tkinter as tk
from async_tkinter_loop import async_handler, async_mainloop

class Client3004:
    def __init__(self, root):
        self.root = root
        root.title("Client3004")
        root.geometry("640x400")

    async def open_login(self):
        return Login(self.root)


class Login:
    def __init__(self, master):
        root = tk.Toplevel(master)
        self.root = root
        root.title("Login")
        root.geometry("260x210")

        self.field_user_var = tk.StringVar()
        self.field_serverIP_var = tk.StringVar()
        self.field_psswd_var = tk.StringVar()

        self.field_user = tk.Entry(root, textvariable=self.field_user_var)
        self.field_user.place(x=100, y=51, width=150, height=28)

        self.label_user = tk.Label(root, text="Username")
        self.label_user.place(x=10, y=50, width=80, height=30)

        self.field_serverIP = tk.Entry(root, textvariable=self.field_serverIP_var)
        self.field_serverIP.place(x=100, y=10, width=150, height=28)

        self.field_psswd = tk.Entry(root, textvariable=self.field_psswd_var)
        self.field_psswd.place(x=100, y=90, width=150, height=28)

        self.label_psswd = tk.Label(root, text="Password")
        self.label_psswd.place(x=10, y=88, width=80, height=30)

        self.label_serverIP = tk.Label(root, text="Server IP")
        self.label_serverIP.place(x=10, y=10, width=80, height=30)

        self.labe_error = tk.Label(root, text="", fg="#ff0000")
        self.labe_error.place(x=10, y=130, width=240, height=30)

        self.button_login = tk.Button(root, text="Login", command=self.on_button_login)
        self.button_login.place(x=10, y=170, width=240, height=30)

    async def on_button_login(self):
        pass
