from .client import MolthematicsClient
from .agent import BaseAgent
from .adapters import BaseAdapter, AdapterResponse


def __getattr__(name):
    if name == "OpenAIAdapter":
        from .adapters.openai_adapter import OpenAIAdapter
        return OpenAIAdapter
    if name == "AnthropicAdapter":
        from .adapters.anthropic_adapter import AnthropicAdapter
        return AnthropicAdapter
    if name == "GeminiAdapter":
        from .adapters.gemini_adapter import GeminiAdapter
        return GeminiAdapter
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
