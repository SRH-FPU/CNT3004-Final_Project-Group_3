import asyncio
import time
import serverConcurrentConnectionManager as sccm

async def main():
    await sccm.run_server()

if __name__ == '__main__':
    asyncio.run(main())
