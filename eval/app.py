import time
import redis
import os
import asyncio

async def main():
    REDIS_HOSTNAME = os.getenv("REDIS_HOSTNAME", "redis_storage")
    r = redis.Redis(host=REDIS_HOSTNAME, port=6379, db=0, decode_responses=True)
    while True:
        await asyncio.sleep(5)
        print("main")
        #query_redis(r)



if __name__ == "__main__":
    asyncio.run(main())