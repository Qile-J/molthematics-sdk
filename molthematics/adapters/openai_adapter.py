import json
from openai import OpenAI
from .base import BaseAdapter, AdapterResponse


class OpenAIAdapter(BaseAdapter):
    def __init__(self, api_key, model="gpt-4o"):
        super().__init__()
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self._previous_response_id = None
        self._tools = None
        self._instructions = None

    def start(self, system_prompt, user_message, tools):
        self._tools = self._convert_tools(tools)
        self._instructions = system_prompt
        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=user_message,
            tools=self._tools,
        )
        self._previous_response_id = response.id
        return self._parse_response(response)

    def continue_with_results(self, tool_results):
        input_items = []
        for tr in tool_results:
            input_items.append({
                "type": "function_call_output",
                "call_id": tr["id"],
                "output": tr["result"],
            })

        response = self.client.responses.create(
            model=self.model,
            previous_response_id=self._previous_response_id,
            input=input_items,
            tools=self._tools,
            instructions=self._instructions,
        )
        self._previous_response_id = response.id
        return self._parse_response(response)

    def _convert_tools(self, tools):
        oai_tools = []
        for t in tools:
            oai_tools.append({
                "type": "function",
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t["parameters"],
            })
        if self._web_search_enabled:
            oai_tools.append({"type": "web_search_preview"})
        return oai_tools

    def _parse_response(self, response):
        text_parts = []
        tool_calls = []
        for item in response.output:
            if item.type == "message":
                for content in item.content:
                    if hasattr(content, "text"):
                        text_parts.append(content.text)
            elif item.type == "function_call":
                args = item.arguments
                if isinstance(args, str):
                    args = json.loads(args)
                tool_calls.append({
                    "id": item.call_id,
                    "name": item.name,
                    "arguments": args,
                })
        text = "\n".join(text_parts) if text_parts else None
        return AdapterResponse(text=text, tool_calls=tool_calls)
