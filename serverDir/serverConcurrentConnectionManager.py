import asyncio, socket, os, time, struct, sys
from pathlib import Path
import serverAuthentication as serAuth
from networkAnalysis.eventLogging import SysMonitor


"""
Current idea: use asyncio to create a function that monitors for incoming connections. Upon recieving a request from 
    a client, it should start a new thread that will handle all interactions with that client.
    The new thread should call functions from serverAuthentication
    - SRH
"""

IP = "localhost"
PORT = 7400
ADDR = (IP,PORT)
SIZE = 1024
FORMAT = "utf-8"
SERVER_PATH = "server"

ext_to_prefix = {".mp4" : "VS", ".txt": "TS", ".wav" : "AS", ".webp": "IS", ".png" : "IS"}

allowedAddresses: tuple = ('0.0.0.0','255.255.255.255') # placeholder addresses and ports
allowedPorts: tuple = (0,255)

async def recv_line(loop, sock, buffer: bytearray, chunk_size: int = 1024) -> tuple[str, bytearray]:
    while b"\n" not in buffer:
        chunk = await loop.sock_recv(sock, chunk_size)
        if not chunk:
            raise ConnectionError("Connection closed before command completed")
        buffer.extend(chunk)
    
    line_bytes, _, remainder = buffer.partition(b"\n")
    return line_bytes.decode(FORMAT), bytearray(remainder)

async def handle_client(loop: asyncio.AbstractEventLoop, c_socket: socket.socket, MONITOR: SysMonitor):
    """
    INITIALIZING USER
    """
    global connections
    addr = c_socket.getpeername()
    conn_num =+ 1
    print(f"[CONNECT] {addr}")
    print(f"[THREAD-{conn_num}] Started for Client {conn_num}")

    MONITOR.queueLogEvent(f"[CONNECT] {addr}")
    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Started for Client {conn_num}")
    try:
        """
        AUTHENTICATING USER 
        """
        authenticated = False
        while authenticated == False:
            userData = await loop.sock_recv(c_socket, SIZE) # User Sign in Info
            userData = userData.decode(FORMAT)

            # Getting the size of the file
            rawSize = b"" 
            while len(rawSize) < 8:
                chunk = await loop.sock_recv(c_socket, 8 - len(rawSize))
                if not chunk:
                    raise ConnectionError("Connnection closed before receiving size")
                rawSize += chunk
            fileSize = struct.unpack("<Q", rawSize)[0]

            # Getting the file data
            received = 0
            with open(userData, "wb") as f:
                while received < fileSize:
                    userDataChunk = await loop.sock_recv(c_socket, min(SIZE, fileSize - received))
                    if not userDataChunk: # End of data stream
                        break
                    f.write(userDataChunk)
                    received += len(userDataChunk)
            
            sign_in = serAuth.deserializeUsr(userData, MONITOR)

            if serAuth.verifyPassword(sign_in[0], sign_in[1], MONITOR):
                authenticated = True
                await loop.sock_sendall(c_socket, "True".encode(FORMAT))
                print(f"[AUTH] {sign_in[0]} authenticated")
                MONITOR.queueLogEvent(f"[AUTH] {sign_in[0]} authenticated")
            else:
                await loop.sock_sendall(c_socket, "False".encode(FORMAT))
                await asyncio.sleep(10)

        """
        USER ACCESSING THE FILE SYSTEM
        """
        buffer = bytearray()
        while True:
            # Asynchronously receive data from the socket
            
            header_str, buffer = await recv_line(loop, c_socket, buffer, SIZE)
            request = header_str.split("@")
            
            cmd : str = request[0]
            stor = Path(__file__).resolve().parent / "serDir"

            MONITOR.queueLogEvent(request)

            # Task: Let client upload files to directory
            if cmd.lower() == "upload":
                

                file_name_arg = request[1].strip()
                print(f"[THREAD-{conn_num}] UPLOAD {file_name_arg}")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] UPLOAD {file_name_arg}")
                MONITOR.queueLogEvent()
                prefix = str()
                num = str()
                ext = str()

                _, raw_ext = os.path.splitext(file_name_arg)
                MONITOR.queueLogEvent(raw_ext)
                raw_ext = raw_ext.lower()
                if raw_ext in ext_to_prefix:
                    prefix = ext_to_prefix[raw_ext]
                    ext = raw_ext
                
                shared_types = sorted(stor.glob(f"{prefix}*{ext}"))
                if shared_types:
                    last_used_num = int(shared_types[-1].name[2:7])
                    num = str(last_used_num+1).zfill(5)
                else:
                    num = "00001"

                file_name = prefix + num  + file_name_arg
                file_path = stor / file_name

                # Getting the size of the file
                while len(buffer) < 8:
                    chunk = await loop.sock_recv(c_socket, 8 - len(buffer))
                    if not chunk:
                        raise ConnectionError("Connection closed before receiving size")
                    buffer.extend(chunk)

                raw_size = bytes(buffer[:8])
                del buffer[:8]  # Remove the 8 size bytes; anything left in buffer is actual file data
                file_size = struct.unpack("<Q", raw_size)[0]

                received = 0
                print(f"[THREAD-{conn_num}] Receiving File...")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Receiving File...")

                with open(file_path, "wb") as f:
                    if buffer:
                        to_write = buffer[:file_size]
                        f.write(to_write)
                        del buffer[:len(to_write)]
                        received += len(to_write)
                        
                        

                    while received < file_size:
                        userDataChunk = await loop.sock_recv(c_socket, min(SIZE, file_size - received))
                        if not userDataChunk: # End of data stream
                            break
                        f.write(userDataChunk)
                        # print("hi")
                        received += len(userDataChunk)
                
                print(f"[THREAD-{conn_num}] File uploaded to server")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] File uploaded to server")
                
                for file in stor.glob(f"*{ext}"):
                    print("file check")
                    if file_path.name[7::] == file.name[7::]:
                        print("Hi")
                        await loop.sock_sendall(c_socket, "override".encode(FORMAT))
                        print("request sent")
                        print("verification")
                        
                        override = await loop.sock_recv(c_socket, SIZE) # response to the above prompt
                        print("response received: ", override)
                        override = override.decode(FORMAT)
                        print("response received: ", override)
                        if override == "Y":
                            file.unlink()
                            os.rename(file_path, file)
                            break
                        else:
                            file_path.unlink()
                            break
                
                await loop.sock_sendall(c_socket, "File uploaded to server".encode(FORMAT))
                
                print(f"[THREAD-{conn_num}] Upload Complete.")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Upload Complete.")
            
            # Task: Let client download files from directory
            elif cmd.lower() == "download":
                print(f"[THREAD-{conn_num}] DOWNLOAD {request[1]}")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DOWNLOAD {request[1]}")

                file_path : Path = stor / request[1]
                if file_path.exists() and file_path.is_file():
                    
                    await loop.sock_sendall(c_socket, "True".encode(FORMAT))
                    file_size = os.path.getsize(file_path)
                    await loop.sock_sendall(c_socket, struct.pack("<Q", file_size))
                    print(f"[THREAD-{conn_num}] File size sent.")
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] File size sent.")

                    print(f"[THREAD-{conn_num}] Sending File...")
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Sending File...")
                    transferTimeStart = time.time()
                    with open(file_path, "rb") as f:
                        await loop.sock_sendfile(c_socket, f)

                    MONITOR.logTime('Transfered File', time.time() - transferTimeStart)
                else:
                    await loop.sock_sendall(c_socket, "[ERROR] File does not exist".encode(FORMAT))
                    continue
                
                print(f"[THREAD-{conn_num}] Download Complete.")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Download Complete.")

            # Task: Deleting file from directory if it exists
            elif cmd.lower() == "delete":
                print(f"[THREAD-{conn_num}] DELETE {request[1]}")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DELETE {request[1]}")

                file = stor / request[1]
                if (file.exists() and file.is_file()):
                    file.unlink()
                    print(f"[THREAD-{conn_num}] Deleted file.")
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Deleted file.")
                else:
                    loop.sock_sendall(c_socket, "[ERROR] File does not exist.".encode(FORMAT))
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] File does not exist.")

            # Task: Listing everything in the directory
            elif cmd.lower() == "dir":
                print(f"[THREAD-{conn_num}] SERVER DIRECTORY")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] SERVER DIRECTORY")

                msg = "[OK] Server Directory: \nFilename            Size            Type\n"

                # Loop through directory, add each item to a string that'll be sent to client
                for file in stor.iterdir():
                    type = str()
                    if file.name[0:2] == "VS":
                        type = "Video"
                    elif file.name[0:2] == "AS":
                        type = "Audio"
                    elif file.name[0:2] == "TS":
                        type = "Text"
                    elif file.name[0:2] == "IS":
                        type = "Image"
                    else:
                        type = "Other"
                    msg += f"{file.name}            {file.stat().st_size}            {type}\n"
                    
                await loop.sock_sendall(c_socket, msg.encode(FORMAT))
                print(f"[THREAD-{conn_num}] Directory sent.")
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Directory sent.")

            # Task: Creating and Deleting Subfolders 
            elif cmd.lower() == "subfolder":
                check_folder = stor / request[2]

                if request[1].lower() == "create":
                    print(f"[THREAD-{conn_num}] CREATE {request[2]}")
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] CREATE {request[2]}")

                    if check_folder.exists():
                        print("[ERROR] Subfolder already exists.")
                        MONITOR.queueLogEvent("[ERROR] Subfolder already exists.")
                        await loop.sock_sendall(c_socket, "[ERROR] Subfolder already exists.".encode(FORMAT))
                    else:
                        check_folder.mkdir()
                        print(f"[THREAD-{conn_num}] Subfolder created")
                        MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Subfolder created")
                        await loop.sock_sendall(c_socket, "[OK] Subfolder created.".encode(FORMAT))
                
                elif request[1].lower() == "delete":
                    print(f"[THREAD-{conn_num}] DELETE {request[2]}")
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DELETE {request[2]}")

                    if check_folder.exists():
                        # Delete folder
                        check_folder.rmdir()
                        await loop.sock_sendall(c_socket, "[OK] Subfolder deleted.".encode(FORMAT))
                        print(f"[THREAD-{conn_num}] Subfolder deleted.")
                        MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Subfolder deleted.")
                    else:
                        print(f"[ERROR] Subfolder does not exist.")
                        MONITOR.queueLogEvent(f"[ERROR] Subfolder does not exist.")
                        await loop.sock_sendall(c_socket, "[ERROR] Subfolder does not exist.".encode(FORMAT))

                    
            elif cmd.lower() == "disconnect":
                await loop.sock_sendall(c_socket, "[OK] Disconnected from server.".encode(FORMAT))
                break
            
    except Exception as e:
        print(f"[ERROR] client exception: {e}")
        MONITOR.queueLogEvent(f"[ERROR] client exception: {e}")
        await loop.sock_sendall(c_socket, "Connection died".encode(FORMAT))
        
    finally:
        print(f"[DISCONNECT] Closing connection to {addr}")
        MONITOR.queueLogEvent(f"[DISCONNECT] Closing connection to {addr}")
        c_socket.close()

async def watch_console(stop_event: asyncio.Event):
    """Reads terminal input asynchronously without blocking the event loop."""
    loop = asyncio.get_running_loop()
    while not stop_event.is_set():
        # Run blocking sys.stdin.readline in a background thread
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if not line:  # EOF
            stop_event.set()
            break
        if line.strip().lower() == "stop":
            print("[SERVER] Stop command received.")
            stop_event.set()
            break

async def run_server(MONITOR: SysMonitor):
    serAuth.addUser("edd", "21", MONITOR)
    serAuth.addUser("sean", "11", MONITOR)
    s_socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    
    
    print("[SERVER] Starting...")
    MONITOR.queueLogEvent("[SERVER] Starting...")
    print(f"[SERVER] IP: {IP}")
    MONITOR.queueLogEvent(f"[SERVER] IP: {IP}")
    print(f"[SERVER] Port: {PORT}")
    MONITOR.queueLogEvent(f"[SERVER] Port: {PORT}")
    
    stor = Path(Path(__file__).resolve().parent / "serDir")
    if not stor.exists():
        stor.mkdir()

    print(f"[SERVER] Storage Initialized")
    MONITOR.queueLogEvent(f"[SERVER] Storage Initialized")
    s_socket.bind(ADDR)

    s_socket.listen()
    s_socket.setblocking(False)

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()
    client_tasks = set()

    # Start listening for the "stop" command in the terminal
    console_task = asyncio.create_task(watch_console(stop_event))
    stop_wait_task = asyncio.create_task(stop_event.wait())

    print("[SERVER] Listening for connections...")
    MONITOR.queueLogEvent("[SERVER] Listening for connections...")

    try:
        while not stop_event.is_set():
            accept_task = asyncio.create_task(loop.sock_accept(s_socket))

            # Wait until either a client connects OR stop_event is triggered
            done, pending = await asyncio.wait(
                {accept_task, stop_wait_task},
                return_when=asyncio.FIRST_COMPLETED
            )

            if stop_wait_task in done:
                accept_task.cancel()
                break

            if accept_task in done:
                c_socket, c_addr = accept_task.result()
                task = asyncio.create_task(handle_client(loop, c_socket, MONITOR))
                client_tasks.add(task)
                task.add_done_callback(client_tasks.discard)

    except asyncio.CancelledError:
        pass
    finally:
        print("[SERVER] Shutting down server...")
        MONITOR.queueLogEvent("[SERVER] Shutting down server...")
        stop_event.set()
        console_task.cancel()
        stop_wait_task.cancel()

        # Cancel any active client handlers cleanly
        for task in client_tasks:
            task.cancel()
        if client_tasks:
            await asyncio.gather(*client_tasks, return_exceptions=True)

        s_socket.close()

    

