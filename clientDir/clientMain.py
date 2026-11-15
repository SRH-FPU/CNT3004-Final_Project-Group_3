import asyncio, time, hashlib
import clientInterface as ci
import tkinter as tk
from async_tkinter_loop import async_handler, async_mainloop
'''

TO-DO
- DONE Figure out the interface and how it accepts user/password
- DONE Integrate that into encryption process
- DONE Initiating server connection
- DONE Authentification
- will figure out tomorrow Maintaining socket connection
- DONE UI
- Uploading files to server
- Downloading files from server
- Deleting files from server
- Viewing a list of files/subdir in folder
- Create/delete subfolders in server storage

'''
async def main():
    root = tk.Tk()
    app = ci.Client(root)
    await app.open_login()
    root.mainloop()
    


if __name__ == '__main__':
    asyncio.run(main())
