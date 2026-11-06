import asyncio, socket, queue
from pathlib import Path
from datetime import date, datetime

"""
To Collect:
    Upload & Download Speed
    File Transfer Time
    System Response Time

Log collected data to a file created on server startup.
    Maybe include time stamps.
    
To Implement: 
    packageSysData()
    _parseSysData()
    queueLogSysData()
"""

_logQueue: queue.Queue = queue.Queue() # Queue to allow logging events from async functions
_sysDataQueue: queue.Queue = queue.Queue() # Queue to allow logging data from multiple connections

def createLogFile(prefix: str = "")->str:
    """
    Create log file of the name <date>_<num>.log where <date> it the current date
        and <num> the number of files made on <date>.
    Returns the name of the log file for use elsewhere.
    """
    fileNum: int = 0
    if prefix != "":
        prefix += '_'
    logPath: Path = Path(f"{prefix}{date.today}_{fileNum}.log")
    while logPath.exists():
        fileNum += 1
    open(logPath.name, "wt").close()
    return logPath.name

def _createEvent(event: str)->str:
    """
    Creates an event to be logged in the log file
    Do not use outside eventLogging.py
    """
    return f"{datetime.today()}: {event}"

def packageSysData():
    pass

def _parseSysData():
    pass

def queueLogEvent(event: str)->None:
    """
    Adds <event> to _logQueue

    Should be called from asynchronous functions
    """
    _logQueue.put(_createEvent(event))

def queueLogSysData(data: None)->None:
    """
    Adds <data> to _sysDataQueue
    """
    pass

# The following functions should be called regularly from serverMain.py
def logEvent(file: str, event: str)->None:
    """
    Logs <event> to <file>
    """
    with open(file, 'wt') as f:
        f.write(_logQueue.get()+"\n")

def logSysData(file: str, data)->None:
    """
    Logs <data> to <file>
    """
    with open(file, 'wt') as f:
        f.write(_logQueue.get() + "\n")