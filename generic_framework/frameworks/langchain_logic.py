
import os
from flask import json
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

import redis
from base_framework import FrameworkLogic
from frameworks.langchain_model_adapters.langchain_azure_openai_adapter import (
    generate_chat_model as generate_azure_chat_model,
)
from frameworks.langchain_model_adapters.langchain_openai_adapter import (
    generate_chat_model as generate_openai_chat_model,
)

MODEL_ADAPTERS = {
    "openai": generate_openai_chat_model,
    "azure_openai": generate_azure_chat_model,
}


class LangchainLogic(FrameworkLogic):

    
    async def initialize(self):
        try:
            self.mcp_url = os.environ["MCP_URL"]
            self.redis_hostname = os.getenv("REDIS_HOSTNAME","redis_storage")
            self.mcp_tools = []
            model_provider = os.getenv("MODEL_PROVIDER", "openai").lower()
        except Exception as e:
            print(f"Error loading environment variables {e}")
            raise

        try:
            self.mcp_client = MultiServerMCPClient({
                "local":{
                "transport": "streamable_http",
                "url": self.mcp_url,
                }
            })
            self.mcp_tools = await self.mcp_client.get_tools()
        except Exception as e:
            print(f"Error connecting to the MCP server {e}")
            raise

        
        try:
            model_factory = MODEL_ADAPTERS[model_provider]
        except KeyError as e:
            raise ValueError(f"Unsupported LangChain model provider: {model_provider}") from e

        try:
            model = model_factory()
            self.agent = create_agent(
                model=model,
                tools=self.mcp_tools,
            )
        except Exception as e:
            print(f"Error constructing the agent {e}")
            raise


        
        self.redis_client = None
        try:
            self.redis_client = redis.Redis(host=self.redis_hostname, port=6379, db=0, decode_responses=True)
            self.redis_client.set("system_status", "ready")
            print(f"Connected to Redis at {self.redis_hostname}!")
            print("r",self.redis_client)
        except Exception as e:
            print(f"Error connecting to Redis: {e}")
            raise


    async def run_task(self,user_query:str):

        print("user_query:", user_query)
        result = await self.agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a concise AI assistant.",
                    },
                    {
                        "role": "user",
                        "content": user_query,
                    },
                ]
            },
            {"recursion_limit": 10},
        )

        final_message = result["messages"][-1]
        print(f"\nAI Response:\n{final_message.content}")
        try:
            task_packet = {
                "user_query": user_query,
                "test": "testing"
            }
            # LPUSH adds the item to the list named 'benchmark_tasks'
            # It returns the new length of the list
            queue_length = self.redis_client.lpush("test_tasks", json.dumps(task_packet))
        except Exception as e:
            print(f"Error pushing to Redis: {e}")
    

if __name__ == "__main__":
    pass
    #run_task()