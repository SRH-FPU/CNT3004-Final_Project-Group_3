import asyncio
import socket
import time
import serverAuthentication

"""
Current idea: use asyncio to create a function that monitors for incoming connections. Upon recieving a request from 
    a client, it should start a new thread that will handle all interactions with that client.
    The new thread should call functions from serverAuthentication
    - SRH
"""

allowedAddresses: tuple = ('0.0.0.0','255.255.255.255') # placeholder addresses and ports
allowedPorts: tuple = (0,255)

