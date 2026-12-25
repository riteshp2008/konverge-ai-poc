"""Creates the chat model. The only module that knows the LLM is Bedrock-hosted."""

from __future__ import annotations

from langchain_aws import ChatBedrockConverse
from langchain_core.language_models import BaseChatModel

from konverge_agent.config import Settings


def create_chat_model(settings: Settings) -> BaseChatModel:
    """An OpenAI model (gpt-oss) invoked through the Amazon Bedrock Converse API.

    Credentials come from the standard boto3 chain (env vars, profile, SSO, role).
    """
    return ChatBedrockConverse(
        model=settings.bedrock_model_id,
        region_name=settings.aws_region,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )
