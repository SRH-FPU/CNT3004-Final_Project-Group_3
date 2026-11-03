from hashlib import pbkdf2_hmac
import secrets
import string
import pickle   # Store python objects as a binary file
import time     #

users: dict[str,tuple[str,bytes]]
"""
Example: 'DistantFronteir33+':('b09faa93dc',b'A0e1AAd4kL')
"""

def checkUser(usr: str)->bool:
    """
    Returns true if the user exists.
    """
    return usr in users.keys()

def addUser(usr: str, psswd: str)->None:
    """
    Add a new user with the given password.
    """
    salt: bytes = (''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5*len(usr)))).encode()
    hasher = pbkdf2_hmac('sha256', psswd.encode(), salt, 500000)
    passTup: tuple[str,bytes] = (hasher.hex(),salt)
    users.update({usr:passTup})

def verifyPassword(usr: str, psswd: str)->bool:
    """
    Returns true if the hash of the provided password matches the stored password hash.
    """
    if checkUser(usr):
        hasher = pbkdf2_hmac('sha256', psswd.encode(), users[usr][1], 500000)
        return users[usr][0] == hasher.hex()
    return False