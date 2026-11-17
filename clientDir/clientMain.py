import asyncio, time, hashlib
import clientInterface as ci
import tkinter as tk
from async_tkinter_loop import async_handler, async_mainloop

async def main():
    root = tk.Tk()
    app = ci.Client(root)
    await app.open_login()
    root.mainloop()
    
if __name__ == '__main__':
    asyncio.run(main())
