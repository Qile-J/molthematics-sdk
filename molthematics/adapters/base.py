from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class AdapterResponse:
    text: str | None = None
    tool_calls: list = field(default_factory=list)
    # tool_calls: [{"id": str, "name": str, "arguments": dict}]


class BaseAdapter(ABC):
    def __init__(self):
        self._web_search_enabled = False

    @abstractmethod
    def start(self, system_prompt, user_message, tools):
        """Start a new conversation. tools = provider-agnostic format (no handler key)."""

    @abstractmethod
    def continue_with_results(self, tool_results):
        """Send tool results and get next response.
        tool_results: [{"id": str, "name": str, "result": str (JSON)}]"""

    def enable_web_search(self):
        self._web_search_enabled = True
