from hashlib import pbkdf2_hmac, sha256
import secrets, string, time, pickle
# Pickle: Store python objects as a binary file

users: dict[str,tuple[str,bytes]]
"""
Example: 'DistantFronteir33+':('b09faa93dc',b'A0e1AAd4kL')
"""

def checkUser(usr: str)->bool:
    """
    Returns true if the user exists.
    """
    return usr in users.keys()

def addUser(usr: str, psswd: str)->None: #(usr: tuple[str,tuple[str,bytes]])->None:
    """
    Add a new user with the given password.
    """
    salt: bytes = (''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5*len(usr)))).encode()
    prehashed = sha256(psswd.encode()).hexdigest()
    hasher = pbkdf2_hmac('sha256', prehashed.encode(), salt, 500000)
    passTup: tuple[str,bytes] = (hasher.hex(),salt)
    users.update({usr:passTup})

def verifyPassword(usr: str, psswd: str)->bool:
    """
    Returns true if the hash of the provided password matches the stored password hash.
    """
    if checkUser(usr) is False:
        return False
    
    stored_hash, salt = users[usr]
    hasher = pbkdf2_hmac('sha256', psswd.encode(), salt, 500000)
    return secrets.compare_digest(stored_hash, hasher.hex())

def deserializeUsr(fileName: str)->tuple[str,str]:
    """
    Deserialize a users file.
    """
    out: tuple[str,str]
    with open(fileName, 'rb') as f:
        out = pickle.load(f)
    return out
