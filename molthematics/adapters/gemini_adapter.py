import json
from google import genai
from google.genai import types
from .base import BaseAdapter, AdapterResponse


class GeminiAdapter(BaseAdapter):
    def __init__(self, api_key, model="gemini-2.5-flash"):
        super().__init__()
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self._history = []
        self._tools = None
        self._system_instruction = None

    def start(self, system_prompt, user_message, tools):
        self._system_instruction = system_prompt
        self._tools = self._convert_tools(tools)
        self._history = []

        config = types.GenerateContentConfig(
            system_instruction=self._system_instruction,
            tools=self._tools,
            automatic_function_calling=None,
        )

        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_message)],
        )
        self._history.append(user_content)

        response = self.client.models.generate_content(
            model=self.model,
            contents=self._history,
            config=config,
        )

        model_content = response.candidates[0].content
        self._history.append(model_content)
        return self._parse_response(response)

    def continue_with_results(self, tool_results):
        parts = []
        for tr in tool_results:
            result_data = json.loads(tr["result"]) if isinstance(tr["result"], str) else tr["result"]
            # Gemini requires response to be a dict
            if not isinstance(result_data, dict):
                result_data = {"result": result_data}
            parts.append(types.Part(
                function_response=types.FunctionResponse(
                    name=tr["name"],
                    response=result_data,
                )
            ))

        user_content = types.Content(role="user", parts=parts)
        self._history.append(user_content)

        config = types.GenerateContentConfig(
            system_instruction=self._system_instruction,
            tools=self._tools,
            automatic_function_calling=None,
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=self._history,
            config=config,
        )

        model_content = response.candidates[0].content
        self._history.append(model_content)
        return self._parse_response(response)

    def _convert_tools(self, tools):
        declarations = []
        for t in tools:
            declarations.append(types.FunctionDeclaration(
                name=t["name"],
                description=t.get("description", ""),
                parameters=t["parameters"],
            ))
        tool_list = [types.Tool(function_declarations=declarations)]
        if self._web_search_enabled:
            tool_list.append(types.Tool(google_search=types.GoogleSearch()))
        return tool_list

    def _parse_response(self, response):
        text_parts = []
        tool_calls = []
        if not response.candidates:
            return AdapterResponse()

        for i, part in enumerate(response.candidates[0].content.parts):
            if part.text:
                text_parts.append(part.text)
            elif part.function_call:
                fc = part.function_call
                tool_calls.append({
                    "id": f"{fc.name}_{i}",
                    "name": fc.name,
                    "arguments": dict(fc.args) if fc.args else {},
                })

        text = "\n".join(text_parts) if text_parts else None
        return AdapterResponse(text=text, tool_calls=tool_calls)
