from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq

SUPPORTED_MODELS = {
    "groq": ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"],
    "gemini": ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash", "gemini-2.5-pro"],
    "openai": ["gpt-5.4-mini", "gpt-4o-mini", "gpt-4o"],
    "anthropic": ["claude-sonnet-4-5", "claude-3-5-haiku-20241022"],
}

# These exact names also form part of the existing Pinecone namespace.
EMBEDDING_MODELS = {
    "gemini": "models/gemini-embedding-001",
    "openai": "text-embedding-3-small",
}
EMBEDDING_DIMENSIONS = {"openai": 1536, "gemini": 3072}


def resolve_embeddings(provider, api_key, embed_provider=None, embed_api_key=None):
    if provider not in SUPPORTED_MODELS:
        raise ValueError("Unsupported chat provider")
    default = {"groq": "gemini", "anthropic": "openai"}.get(provider, provider)
    target = embed_provider or default
    if target not in EMBEDDING_MODELS:
        raise ValueError("Unsupported embedding provider")
    key = (embed_api_key or "").strip()
    if target == provider:
        key = key or api_key.strip()
    if not key or (target != provider and key == api_key.strip()):
        raise ValueError(f"Enter a separate {target} key for embeddings")
    if key.startswith("gsk_"):
        raise ValueError("A Groq key cannot be used for embeddings")
    return target, key


def get_embeddings(provider, embed_api_key):
    if provider not in EMBEDDING_MODELS:
        raise ValueError("Unsupported embedding provider")
    model = EMBEDDING_MODELS[provider]
    dimensions = EMBEDDING_DIMENSIONS[provider]
    if provider == "openai":
        client = OpenAIEmbeddings(api_key=embed_api_key, model=model, dimensions=dimensions)
    else:
        client = GoogleGenerativeAIEmbeddings(google_api_key=embed_api_key, model=model)
    return client, dimensions


def get_llm(provider, model, api_key):
    if provider == "gemini":
        model = model.removeprefix("models/")
    if model not in SUPPORTED_MODELS.get(provider, []):
        raise ValueError("Unsupported model for this provider")
    if not api_key.strip():
        raise ValueError("A chat API key is required")
    if provider == "groq":
        return ChatGroq(model=model, api_key=api_key, max_tokens=2048, max_retries=1)
    if provider == "openai":
        return ChatOpenAI(model=model, api_key=api_key)
    if provider == "anthropic":
        return ChatAnthropic(model=model, api_key=api_key)
    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key)
