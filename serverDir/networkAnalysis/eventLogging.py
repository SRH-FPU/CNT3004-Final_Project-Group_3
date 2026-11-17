import asyncio, psutil
from pathlib import Path
from datetime import date, datetime

def _createLogFile(prefix: str = "")->str:
    """
    Create log file of the name <prefix><date>_<num>.log where <date> it the current date
        and <num> the number of files made on <date>.
    Returns the name of the log file for use elsewhere.
    """
    fileNum: int = 0
    if prefix != "":
        prefix += '_'
    logPath: Path = Path(f"{prefix}{str(date.today())}_{fileNum}.log")
    while logPath.exists():
        fileNum += 1
        logPath = Path(f"{prefix}{str(date.today())}_{fileNum}.log")
    logPath.touch() #open(logPath.name, "wt").close()
    return logPath.name


def _createEvent(event: str)->str:
    """
    Creates an event to be logged in the log file.
    Do not use outside eventLogging.py
    """
    return f"{datetime.today()}: {event}"

class SysMonitor:
    """
    System Monitor Class
    Server should create one instance of this class.
    """

    def __init__(self):
        self._SYSLOGPATH: str = _createLogFile("sysData")
        self._EVENTLOGPATH: str = _createLogFile("eventLog")
        self._LOGQUEUE: asyncio.Queue = asyncio.Queue() # Queue to allow logging events from async functions
        self._SYSDATAQUEUE: asyncio.Queue = asyncio.Queue() # Queue to allow logging data from multiple connections
        self._DOLOGGING: bool = False

    def toggleLogging(self)->None:
        self._DOLOGGING = not self._DOLOGGING

    def getLoggingStatus(self)->bool:
        return self._DOLOGGING

    async def monitorNetwork(self, interval: float=0.5)->None:
        """
        Monitors system-wide network utilization and adds it to the Systen Log queue.
        Should be called as part of a task group.
        """
        while self._DOLOGGING:
            monitor_start = psutil.net_io_counters()
            await asyncio.sleep(interval)
            monitor_end = psutil.net_io_counters()

            bps_down: float = (monitor_end[1] - monitor_start[1]) / interval
            bps_up: float = (monitor_end[0] - monitor_start[0]) / interval
            self.queueLogSysData(f'Upload {bps_up} bps, Download {bps_down} bps')

    async def logger(self, interval: float=0.1)->None:
        """
        Pulls queue items and adds them to the relevant log files.
        Should be called as part of a task group.
        """
        while self._DOLOGGING:
            if not(self._LOGQUEUE.empty()):
                self._logEvent()
            if not(self._SYSDATAQUEUE.empty()):
                self._logSysData()
            await asyncio.sleep(interval)

    def logTime(self, task: str, duration: float)->None:
        """
        Appends time to complete <task> _SYSDATAQUEUE.
        """
        self.queueLogSysData(f'{task} in {duration} seconds')

    def queueLogEvent(self, event: str)->None:
        """
        Adds <event> to the Event queue.
        Should be called from coroutines.
        """
        self._LOGQUEUE.put_nowait(_createEvent(event))

    def queueLogSysData(self, data)->None:
        """
        Adds <data> to the System Data queue.
        Should be called from coroutines.
        """
        self._SYSDATAQUEUE.put_nowait(_createEvent(str(data)))

    def _logEvent(self)->None:
        """
        Logs <event> to Event log file.
        Internal use only.
        """
        #print(event)
        with open(self._EVENTLOGPATH, 'at') as f:
            f.write(str(self._LOGQUEUE.get_nowait()) + "\n")

    def _logSysData(self)->None:
        """
        Logs <data> to System Data log file.
        Internal use only.
        """
        #print(data)
        with open(self._SYSLOGPATH, 'at') as f:
            f.write(str(self._SYSDATAQUEUE.get_nowait()) + "\n")