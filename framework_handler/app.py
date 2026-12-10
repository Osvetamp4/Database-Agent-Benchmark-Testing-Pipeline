import docker
import os
import asyncio
import redis
from flask import json
from dotenv import dotenv_values

# 1. Connect to the local Docker engine
client = docker.from_env()
hashed_containers = dict() # {container_id: container object}
#need to somehow handoff the information of the container id to a redis container.
#framework_handler only handles creation of the containers, send relevant information to a REDIS container

additional_model_environment = {
    "azure_openai": "/app/langchain_azure_openai.env"
}

def spawn_worker(framework_name,api_key, user_query):
    print(f"Handler: Spawning unique worker for {framework_name}...")

    model_provider = os.getenv("MODEL_PROVIDER", "openai").strip().lower()
    env_file = additional_model_environment.get(model_provider)
    extra_provider_environment = {}
    if env_file:
        if not os.path.isfile(env_file):
            print(f"Model provider env file not found: {env_file}")
            #raise FileNotFoundError(f"Model provider env file not found: {env_file}")
        extra_provider_environment = {
            name: value
            for name, value in dotenv_values(env_file).items()
            if value is not None
        }

    # 2. Run the baked image
    try:
        container = client.containers.run(
            image="universal-worker",  # Use the exact name you baked

            # 3. Inject the "Soul" (Variables)
            environment={
                **extra_provider_environment,
                "FRAMEWORK_TYPE": framework_name,
                "MODEL_CREDENTIALS": api_key,
                "MODEL_PROVIDER": model_provider,
                "MODEL_NAME": os.environ["MODEL_NAME"],
                "USER_QUERY": user_query,
                "REDIS_HOSTNAME": "redis_storage",
                "MCP_URL": os.environ["MCP_URL"],
                "PYTHONUNBUFFERED": 1
            },

            # 4. Networking & Cleanup
            detach=True,                    # Run in background
            #auto_remove=True,                # Automatically delete when done (no orphans!)
            network="database-agent-benchmark-testing-pipeline_default"
        )
    except Exception as e:
        print(f"Handler: Failed to create worker container for {framework_name}: {e}")
        raise
    container_id = container.id
    hashed_containers[container_id] = container
    print(f"Handler: Spawned container {container_id} for {framework_name}")
    print(hashed_containers)

async def main(): #Input ENV: FRAMEWORK_LIST, MODEL_API_KEY, USER_QUERY
    framework_list = os.getenv("FRAMEWORK_LIST", "null").split(",") 
    model_api_key = os.environ["MODEL_CREDENTIALS"]
    user_query = os.getenv("USER_QUERY", "What is the status of my database?")

    REDIS_HOSTNAME = os.getenv("REDIS_HOSTNAME", "redis_storage")
    r = redis.Redis(host=REDIS_HOSTNAME, port=6379, db=0, decode_responses=True)

    for i in framework_list:
        try:
            spawn_worker(i, model_api_key, user_query)
        except Exception as e:
            print(f"Handler: Could not spawn worker for {i}: {e}")
    while True:
        pass

if __name__ == "__main__":
    asyncio.run(main())