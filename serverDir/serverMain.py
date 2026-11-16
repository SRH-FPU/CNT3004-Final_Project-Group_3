import asyncio
import serverConcurrentConnectionManager as SCCM
from networkAnalysis.eventLogging import SysMonitor

async def main():
    MONITOR: SysMonitor = SysMonitor()
    if not MONITOR.getLoggingStatus():
        MONITOR.toggleLogging()

    async with asyncio.TaskGroup() as tg:
        server = tg.create_task(SCCM.run_server(MONITOR))
        netMonitor = tg.create_task(MONITOR.monitorNetwork())
        loging = tg.create_task(MONITOR.logger())

if __name__ == '__main__':
    asyncio.run(main())
