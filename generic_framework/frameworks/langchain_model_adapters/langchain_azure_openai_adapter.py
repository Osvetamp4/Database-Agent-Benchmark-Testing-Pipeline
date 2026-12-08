import os

from langchain_openai import AzureChatOpenAI


def generate_chat_model():
    return AzureChatOpenAI(
        azure_deployment=os.environ["MODEL_NAME"],
        api_version=os.environ["AZURE_OPENAI_API_VERSION"],
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["MODEL_CREDENTIALS"],
    )
