import os

from langchain.chat_models import init_chat_model


def generate_chat_model():
    return init_chat_model(
        model=os.environ["MODEL_NAME"],
        model_provider="openai",
        api_key=os.environ["MODEL_CREDENTIALS"],
    )