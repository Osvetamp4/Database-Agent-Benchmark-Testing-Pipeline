import os
import asyncio
import importlib
import importlib.util
import sys
import json
import redis
import socket
from base_framework import FrameworkLogic
from shared.worker_status import WorkerStatus
#python loads the program entry point(this file) as __main__
#classes in this program entry point are named __main__.class_name not generic.class_name
#__main__.class is not generic.class


async def health_check(redis_client, initialization_task):
    if initialization_task.cancelled():
        return WorkerStatus.FAILED
    if not initialization_task.done():
        return WorkerStatus.STARTING
    if initialization_task.exception() is not None:
        return WorkerStatus.FAILED

    try:
        if await asyncio.to_thread(redis_client.ping):
            return WorkerStatus.HEALTHY
    except redis.RedisError:
        pass

    return WorkerStatus.UNHEALTHY



async def _receive_messages(pubsub, pending_messages):
    while True:
        message = pubsub.get_message(
            ignore_subscribe_messages=True,
            timeout=0.0,
        )
        if message is not None:
            pending_messages.put_nowait(message["data"])
        else:
            await asyncio.sleep(0.1)


async def main(): #INPUT ENV: FRAMEWORK_TYPE, USER_QUERY, GOOGLE_API_KEY
    framework = os.getenv("FRAMEWORK_TYPE", "langchain")
    user_query = os.getenv("USER_QUERY", "What is the status of my database?")
    
    print(f"--- [SOCKET] Activating {framework} Plug ---")

    try:

        module_file = os.path.join("frameworks",f"{framework}_logic.py")#change to no framework folder
        spec = importlib.util.spec_from_file_location(f"{framework}_logic", module_file)
        logic_module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = logic_module
        spec.loader.exec_module(logic_module)
        framework_class_name = f"{framework.capitalize()}Logic"
        logic_class = getattr(logic_module,framework_class_name)
        logic = logic_class()

        redis_hostname = os.getenv("REDIS_HOSTNAME", "redis_storage")
        try:
            logic.redis_client = redis.Redis(
                host=redis_hostname,
                port=6379,
                db=0,
                decode_responses=True,
            )
            logic.redis_client.set("system_status", "ready")
            print(f"Connected to Redis at {redis_hostname}!")
        except Exception as e:
            print(f"Error connecting to Redis: {e}")
            raise

        pubsub = logic.redis_client.pubsub()
        pubsub.subscribe("worker-tasks")
        print("Subscribed to Redis channel worker-tasks")

        pending_messages = asyncio.Queue()

        initialization_task = asyncio.create_task(logic.initialize())
        listener_task = asyncio.create_task(
            _receive_messages(pubsub, pending_messages)
        )
        try:
            await initialization_task #add error handling for this so this can be propagated up to framework_handler

            container_id = os.getenv("CONTAINER_ID")
            init_success_message = json.dumps({"container_id": container_id})
            logic.redis_client.publish("worker-init-success", init_success_message)

            while True:
                task_message = await pending_messages.get()
                await logic.run_task(task_message)
        except Exception as error:
            raise error
        finally:
            listener_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass
            pubsub.close()

    except Exception as e:
        print(f"Execution Error: {e}")
        raise
    # while True:
    #     result = await logic.run_task(user_query) #dont run this, this will run forever and waste a shit ton

if __name__ == "__main__":
    asyncio.run(main())