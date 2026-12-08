import os

from langchain_openai import ChatOpenAI


def generate_chat_model():
    return ChatOpenAI(
        model=os.environ["MODEL_NAME"],
        api_key=os.environ["MODEL_CREDENTIALS"],
    )
