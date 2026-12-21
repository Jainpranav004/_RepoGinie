from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings


SUPPORTED_MODELS = {
    "openai": ["gpt-4o", "gpt-4o-mini"],
    "anthropic": ["claude-sonnet-4-5", "claude-3-5-haiku-20241022"],
    "gemini": ["models/gemini-2.5-flash", "models/gemini-2.5-pro"],
}

# Explicit embedding model choices
EMBEDDING_MODELS = {
    "openai": "text-embedding-3-small",
    "gemini": "models/gemini-embedding-001",
}

EMBEDDING_DIMENSIONS = {
    "openai": 1536,
    "gemini": 3072,
}

def resolve_embeddings(
    provider: str,
    api_key: str,
    embed_provider: str | None = None,
    embed_api_key: str | None = None
) -> tuple[str, str]:

    if provider not in SUPPORTED_MODELS:
        raise ValueError("Unsupported LLM provider")

    target = embed_provider or (
        "openai" if provider == "anthropic" else provider
    )

    if target not in EMBEDDING_MODELS:
        raise ValueError("Unsupported embedding provider")

    key = (embed_api_key or "").strip()

    if target == provider:
        key = key or api_key.strip()

    if not key or (
        target != provider and key == api_key.strip()
    ):
        raise ValueError(
            "Provide a separate API key for the embedding provider"
        )

    return target, key

def get_embeddings(provider: str, embed_api_key: str):

    if provider not in EMBEDDING_MODELS:
        raise ValueError(
            f"Unsupported embedding provider: {provider}"
        )

    model = EMBEDDING_MODELS[provider]
    dimensions = EMBEDDING_DIMENSIONS[provider]

    if provider == "openai":

        embeddings = OpenAIEmbeddings(
            api_key=embed_api_key,
            model=model,
            dimensions=dimensions
        )

    elif provider == "gemini":

        embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=embed_api_key,
            model=model
        )

    return embeddings, dimensions
# Map outdated/stale Gemini model names to current supported ones
GEMINI_MODEL_ALIASES = {
    "gemini-1.5-flash": "models/gemini-2.5-flash",
    "gemini-1.5-pro": "models/gemini-2.5-pro",
    "gemini-2.0-flash": "models/gemini-2.0-flash",
    "models/gemini-1.5-flash": "models/gemini-2.5-flash",
    "models/gemini-1.5-pro": "models/gemini-2.5-pro",
    "gemini-2.0-flash-exp": "models/gemini-2.0-flash",
}


def get_llm(provider, model, api_key):

    if provider == "openai":
        return ChatOpenAI(api_key=api_key, model=model)

    elif provider == "anthropic":
        return ChatAnthropic(api_key=api_key, model=model)

    elif provider == "gemini":
        resolved_model = GEMINI_MODEL_ALIASES.get(model, model)
        if resolved_model != model:
            print(f"⚠️  Remapping stale Gemini model '{model}' → '{resolved_model}'")
        return ChatGoogleGenerativeAI(google_api_key=api_key, model=resolved_model)

    else:
        raise ValueError(f"Unsupported provider '{provider}'. Choose from: openai, anthropic, gemini")
