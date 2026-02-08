from .base import BaseAdapter, AdapterResponse

_LAZY_IMPORTS = {
    "OpenAIAdapter": "openai_adapter",
    "AnthropicAdapter": "anthropic_adapter",
    "GeminiAdapter": "gemini_adapter",
}

_SUBMODULES = {"openai_adapter", "anthropic_adapter", "gemini_adapter", "base"}


def __getattr__(name):
    if name in _LAZY_IMPORTS:
        import importlib
        mod = importlib.import_module(f".{_LAZY_IMPORTS[name]}", __name__)
        return getattr(mod, name)
    if name in _SUBMODULES:
        import importlib
        return importlib.import_module(f".{name}", __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
