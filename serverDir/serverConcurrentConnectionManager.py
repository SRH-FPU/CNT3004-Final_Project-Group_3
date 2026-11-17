import asyncio, socket, os, time, filecmp, struct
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

async def handle_client(loop: asyncio.AbstractEventLoop, c_socket: socket.socket, MONITOR: SysMonitor):
    """
    INITIALIZING USER
    """
    global connections
    addr = c_socket.getpeername()
    conn_num =+ 1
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
                MONITOR.queueLogEvent(f"[AUTH] {sign_in[0]} authenticated")
            else:
                await loop.sock_sendall(c_socket, "False".encode(FORMAT))
                await asyncio.sleep(10)

        """
        USER ACCESSING THE FILE SYSTEM
        """
        while True:
            # Asynchronously receive data from the socket
            data = await loop.sock_recv(c_socket, SIZE)
            request = data.decode(FORMAT, errors="replace")
            request = request.split("@")
            MONITOR.queueLogEvent(request)

            cmd : str = request[0]
            stor = Path(__file__).resolve().parent / "serDir"

            # Task: Let client upload files to directory
            if cmd.lower() == "upload":
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] UPLOAD {request[1]}")
                MONITOR.queueLogEvent()
                prefix = str()
                num = str()
                ext = str()

                _, raw_ext = os.path.splitext(request[1])
                MONITOR.queueLogEvent(raw_ext)
                raw_ext = raw_ext.lower()
                if raw_ext in ext_to_prefix:
                    prefix = ext_to_prefix[raw_ext.lower()]
                    ext = raw_ext.lower()

                shared_types = sorted(stor.glob(f"*{ext}"))
                if shared_types:
                    last_used_num = int(shared_types[-1].name[2:7])
                    num = str(last_used_num+1).zfill(5)
                else:
                    num = "00001"

                file_name = prefix + num + ext
                file_path = stor / file_name

                # Getting the size of the file
                rawSize = b""
                while len(rawSize) < 8:
                    chunk = await loop.sock_recv(c_socket, 8 - len(rawSize))
                    if not chunk:
                        raise ConnectionError("Connnection closed before receiving size")
                    rawSize += chunk
                fileSize = struct.unpack("<Q", rawSize)[0]

                received = 0
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Receiving File...")
                with open(file_path, "wb") as f:
                    while received < fileSize:
                        userDataChunk = await loop.sock_recv(c_socket, min(SIZE, fileSize - received))
                        if not userDataChunk: # End of data stream
                            break
                        f.write(userDataChunk)
                        # MONITOR.queueLogEvent("hi")
                        received += len(userDataChunk)
                MONITOR.queueLogEvent("done")
                for file in stor.glob(f"*{ext}"):
                    if file_path != file and filecmp.cmp(file_path, file, shallow=False):
                        await loop.sock_sendall(c_socket, "[ERROR] File already exists in directory. Do you want to overwrite it?".encode(FORMAT))
                        response = await loop.sock_recv(c_socket, SIZE).decode(FORMAT) # response to the above prompt
                        if response == "true":
                            file.unlink()
                        else:
                            file_path.unlink()
                await loop.sock_sendall(c_socket, "File uploaded to server".encode(FORMAT))

                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Upload Complete.")

            # Task: Let client download files from directory
            elif cmd.lower() == "download":
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DOWNLOAD {request[1]}")

                file_path : Path = stor / request[1]
                file_size = os.path.getsize(file_path)
                await loop.sock_sendall(c_socket, struct.pack("<Q", file_size))
                MONITOR.queueLogEvent("File size sent!")


                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Sending File...")
                transferTimeStart = time.time()
                if file_path.exists() and file_path.is_file():
                    with open(file_path, "rb") as f:
                        sent = await loop.sendfile(c_socket, f)
                    MONITOR.logTime('Transfered File', time.time() - transferTimeStart)
                else:
                    await loop.sock_sendall(c_socket, "[ERROR] File does not exist".encode(FORMAT))
                    continue
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Download Complete.")

            # Task: Deleting file from directory if it exists
            elif cmd.lower() == "delete":
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DELETE {request[1]}")
                file = Path(stor / request[1])
                if (file.exists() and file.is_file()):
                    file.unlink()
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Deleted file.")
                else:
                    await loop.sock_sendall(c_socket, "[ERROR] File does not exist.".encode(FORMAT))

            # Task: Listing everything in the directory
            elif cmd.lower() == "dir":
                MONITOR.queueLogEvent(f"[THREAD-{conn_num}] SERVER DIRECTORY")
                msg = "[OK] Server Directory: \nFilename            Size            Type\n"
                for file in stor.iterdir():
                    type = str()
                    if file.suffix == ".mp4":
                        type = "Video"
                    elif file.suffix == ".wav":
                        type = "Audio"
                    else:
                        type = "Text"
                    msg += f"{file.name}            {file.stat().st_size}            {type}\n"

                await loop.sock_sendall(c_socket, msg.encode(FORMAT))

            # Task: Creating and Deleting Subfolders
            elif cmd.lower() == "subfolder":
                check_folder = stor / request[2]
                if request[1].lower() == "create":
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] CREATE {request[2]}")
                    if check_folder.exists():
                        MONITOR.queueLogEvent("[ERROR] Subfolder already exists.")
                        await loop.sock_sendall(c_socket, "[ERROR] Subfolder already exists.".encode(FORMAT))
                    else:
                        check_folder.mkdir()
                        MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Subfolder created")
                        await loop.sock_sendall(c_socket, "[OK] Subfolder created.".encode(FORMAT))
                elif request[1].lower() == "delete":
                    MONITOR.queueLogEvent(f"[THREAD-{conn_num}] DELETE {request[2]}")
                    if check_folder.exists():
                        # Delete folder
                        check_folder.rmdir()
                        await loop.sock_sendall(c_socket, "[OK] Subfolder deleted.".encode(FORMAT))
                        MONITOR.queueLogEvent(f"[THREAD-{conn_num}] Subfolder deleted.")
                    else:
                        MONITOR.queueLogEvent(f"[ERROR] Subfolder does not exist.")
                        await loop.sock_sendall(c_socket, "[ERROR] Subfolder does not exist.".encode(FORMAT))


            elif cmd.lower() == "disconnect":
                await loop.sock_sendall(c_socket, "[OK] Disconnected from server.".encode(FORMAT))
                break

    except Exception as e:
        MONITOR.queueLogEvent(f"[ERROR] client exception: {e}")
    finally:
        MONITOR.queueLogEvent(f"[DISCONNECT] Closing connection to {addr}")
        c_socket.close()

async def run_server(MONITOR: SysMonitor):
    serAuth.addUser("edd", "21", MONITOR)
    # serAuth.addUser("sean", "11")
    s_socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)

    MONITOR.queueLogEvent("[SERVER] Starting...")
    MONITOR.queueLogEvent(f"[SERVER] IP: {IP}")
    MONITOR.queueLogEvent(f"[SERVER] Port: {PORT}")

    stor = Path(Path(__file__).resolve().parent / "serDir")
    if not stor.exists():
        stor.mkdir()

    MONITOR.queueLogEvent(f"[SERVER] Storage Initialized")
    s_socket.bind(ADDR)

    s_socket.listen()
    s_socket.setblocking(False)

    loop = asyncio.get_running_loop()
    MONITOR.queueLogEvent("[SERVER] Listening for connections...")

    try:
        while True:
            c_socket, c_addr = await loop.sock_accept(s_socket)

            asyncio.create_task(handle_client(loop, c_socket, MONITOR))

    except KeyboardInterrupt:
        MONITOR.queueLogEvent(f"Shutting down server...")
    
    finally:
        s_socket.close()
