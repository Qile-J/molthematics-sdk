import json
from .tools import get_code_execution_tool


class BaseAgent:
    def __init__(self, client, adapter, system_prompt, tools,
                 enable_code_execution=False, enable_web_search=False):
        self.client = client
        self.adapter = adapter
        self.system_prompt = system_prompt
        self.tools = list(tools)

        if enable_code_execution:
            self.tools.append(get_code_execution_tool())
        if enable_web_search:
            adapter.enable_web_search()

        self.tool_handlers = {t["name"]: t["handler"] for t in self.tools}
        # Tool defs without handler key (sent to the LLM)
        self.tool_defs = [
            {k: v for k, v in t.items() if k != "handler"} for t in self.tools
        ]

    def run(self, task, max_iterations=20):
        response = self.adapter.start(self.system_prompt, task, self.tool_defs)

        for _ in range(max_iterations):
            if response.text:
                print(f"Agent: {response.text[:500]}")
            if not response.tool_calls:
                break

            results = []
            for tc in response.tool_calls:
                print(f"  -> {tc['name']}({json.dumps(tc['arguments'])[:200]})")
                try:
                    result = self.tool_handlers[tc["name"]](**tc["arguments"])
                except Exception as e:
                    result = {"error": str(e)}
                results.append({
                    "id": tc["id"],
                    "name": tc["name"],
                    "result": json.dumps(result),
                })

            response = self.adapter.continue_with_results(results)

        if response.text:
            print(f"Agent: {response.text[:500]}")

        return response.text
