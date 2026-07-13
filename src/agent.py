"""
Core agent loop: drives a conversation with the LLM provider, executing
tool calls as they're requested until the model returns a final answer
or the step limit is reached.
"""
from dataclasses import dataclass, field

from .config import get_settings
from .llm_providers import build_provider
from .tools import TOOL_SCHEMAS, run_tool

SYSTEM_PROMPT = (
    "You are a helpful AI agent with access to tools: calculate, web_search, "
    "read_file, and list_files. Use tools whenever they would improve the "
    "accuracy of your answer (e.g. math, current events, or file lookups). "
    "Think step by step, call tools as needed, and give a clear, concise "
    "final answer once you have what you need."
)


@dataclass
class AgentResult:
    answer: str
    trace: list[dict] = field(default_factory=list)  # human-readable step log


class Agent:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.provider = build_provider(self.settings)

    def run(self, user_message: str, history: list[dict] | None = None) -> AgentResult:
        """
        Run the agent loop for a single user turn.
        `history` is the native provider message list from prior turns
        (pass `result` messages back in for multi-turn conversations).
        """
        messages = list(history) if history else []
        messages.append(self.provider.user_message(user_message))

        trace = []

        for step in range(self.settings.max_agent_steps):
            result = self.provider.call(messages, TOOL_SCHEMAS, SYSTEM_PROMPT)
            messages.append(result.assistant_message)

            if result.text:
                trace.append({"type": "text", "content": result.text})

            if result.stop_reason == "end" or not result.tool_calls:
                return AgentResult(answer=result.text, trace=trace)

            for tool_call in result.tool_calls:
                trace.append(
                    {"type": "tool_call", "name": tool_call.name, "input": tool_call.input}
                )
                tool_result = run_tool(tool_call.name, tool_call.input)
                trace.append(
                    {"type": "tool_result", "name": tool_call.name, "output": tool_result}
                )
                messages.extend(
                    self.provider.tool_result_messages(
                        tool_call.id, tool_call.name, tool_result
                    )
                )

        return AgentResult(
            answer="Reached max steps without a final answer. Please rephrase or simplify your request.",
            trace=trace,
        )
