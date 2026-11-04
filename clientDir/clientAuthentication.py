from hashlib import sha256
import string, secrets, pickle

def packageUserData(usr: str, psswd: str)->tuple[str, str]:
    """
    Package the user data to send to the server.
    Password is hashed using sha256 algorithm for transmission, then hashed again server-side
        for storage and future comparison.
    """
    hsr = sha256()
    hsr.update(psswd.encode())
    return usr, hsr.hexdigest()

def serializeData(usr: tuple[str, str])->str:
    """
    Serialize the user data to send to the server.
    fileTag is to distimguish this user file from other users that may attempt to connect at the same time.

    Need to send the completed file name to the server with the file.
    """
    fileStart: str = 'clientAuth'
    fileTag: str = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5*len(usr[0])))
    fileExt: str = '.pkl'
    with open(fileStart+fileTag+fileExt, 'wb') as f:
        pickle.dump(usr, f)
    return fileStart+fileTag+fileExt