import json
import anthropic
from .base import BaseAdapter, AdapterResponse


class AnthropicAdapter(BaseAdapter):
    def __init__(self, api_key, model="claude-sonnet-4-5-20250929"):
        super().__init__()
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self._system_prompt = None
        self._messages = []
        self._tools = []

    def start(self, system_prompt, user_message, tools):
        self._system_prompt = system_prompt
        self._tools = self._convert_tools(tools)
        self._messages = [{"role": "user", "content": user_message}]

        response = self.client.messages.create(
            model=self.model,
            system=self._system_prompt,
            messages=self._messages,
            tools=self._tools,
            max_tokens=4096,
        )
        self._messages.append({"role": "assistant", "content": response.content})
        return self._parse_response(response)

    def continue_with_results(self, tool_results):
        # Batch ALL results into one user message
        content = []
        for tr in tool_results:
            content.append({
                "type": "tool_result",
                "tool_use_id": tr["id"],
                "content": tr["result"],
            })
        self._messages.append({"role": "user", "content": content})

        response = self.client.messages.create(
            model=self.model,
            system=self._system_prompt,
            messages=self._messages,
            tools=self._tools,
            max_tokens=4096,
        )
        self._messages.append({"role": "assistant", "content": response.content})
        return self._parse_response(response)

    def _convert_tools(self, tools):
        anthro_tools = []
        for t in tools:
            anthro_tools.append({
                "name": t["name"],
                "description": t.get("description", ""),
                "input_schema": t["parameters"],
            })
        if self._web_search_enabled:
            anthro_tools.append({
                "type": "web_search_20250305",
                "name": "web_search",
                "max_uses": 5,
            })
        return anthro_tools

    def _parse_response(self, response):
        text_parts = []
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input,
                })
        text = "\n".join(text_parts) if text_parts else None
        return AdapterResponse(text=text, tool_calls=tool_calls)
