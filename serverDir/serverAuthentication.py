from hashlib import pbkdf2_hmac, sha256
import secrets, string, time, pickle
from networkAnalysis.eventLogging import SysMonitor
# Pickle: Store python objects as a binary file

users: dict[str,tuple[str,bytes]] = {} # The interpreter doesn't like when this is left undefined.
"""
Example: 'DistantFronteir33+':('b09faa93dc',b'A0e1AAd4kL')
"""

def checkUser(usr: str)->bool:
    """
    Returns true if the user exists.
    """
    return usr in users.keys()

def addUser(usr: str, psswd: str, monitor: SysMonitor)->None: #(usr: tuple[str,tuple[str,bytes]])->None:
    """
    Add a new user with the given password.
    """

    taskStart = time.time()
    salt: bytes = (''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5*len(usr)))).encode()
    prehashed = sha256(psswd.encode()).hexdigest()
    hasher = pbkdf2_hmac('sha256', prehashed.encode(), salt, 500000)
    passTup: tuple[str,bytes] = (hasher.hex(),salt)
    users.update({usr:passTup})
    monitor.logTime('Added User',time.time()-taskStart)

def verifyPassword(usr: str, psswd: str, monitor: SysMonitor)->bool:
    """
    Returns true if the hash of the provided password matches the stored password hash.
    """
    taskStart = time.time()
    if checkUser(usr) is False:
        monitor.logTime('Checked Password Validity',time.time()-taskStart)
        return False
    
    stored_hash, salt = users[usr]
    hasher = pbkdf2_hmac('sha256', psswd.encode(), salt, 500000)

    monitor.logTime('Checked Password Validity', time.time() - taskStart)
    return secrets.compare_digest(stored_hash, hasher.hex())

def deserializeUsr(fileName: str, monitor: SysMonitor)->tuple[str,str]:
    """
    Deserialize a users file.
    """
    taskStart = time.time()
    out: tuple[str,str]
    with open(fileName, 'rb') as f:
        out = pickle.load(f)
    monitor.logTime('Deserialized User Data', time.time() - taskStart)
    return out
