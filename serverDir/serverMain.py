import asyncio
import serverConcurrentConnectionManager as SCCM
from networkAnalysis.eventLogging import SysMonitor

async def main():
    MONITOR: SysMonitor = SysMonitor()
    try:
        if not MONITOR.getLoggingStatus():
            MONITOR.toggleLogging()

        async with asyncio.TaskGroup() as tg:
             tg.create_task(MONITOR.monitorNetwork()) # netMonitor
             tg.create_task(MONITOR.logger()) # logingTask
             tg.create_task(SCCM.run_server(MONITOR)) #server
    except:
        pass

if __name__ == '__main__':
    asyncio.run(main())
