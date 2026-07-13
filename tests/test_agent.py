import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.agent import Agent
from src.llm_providers import StepResult, ToolCall


class FakeProviderToolThenAnswer:
    """Simulates a provider that calls the `calculate` tool once, then answers."""

    def __init__(self):
        self.calls = 0

    def user_message(self, text):
        return {"role": "user", "content": text}

    def tool_result_messages(self, tool_call_id, name, result):
        return [{"role": "tool", "content": result}]

    def call(self, messages, tool_schemas, system):
        self.calls += 1
        if self.calls == 1:
            return StepResult(
                assistant_message={"role": "assistant", "content": "calling calculator"},
                text="",
                tool_calls=[ToolCall(id="1", name="calculate", input={"expression": "2+2"})],
                stop_reason="tool_use",
            )
        return StepResult(
            assistant_message={"role": "assistant", "content": "The answer is 4."},
            text="The answer is 4.",
            tool_calls=[],
            stop_reason="end",
        )


class FakeProviderInfiniteTools:
    """Simulates a provider that never stops calling tools (tests step limit)."""

    def user_message(self, text):
        return {"role": "user", "content": text}

    def tool_result_messages(self, tool_call_id, name, result):
        return [{"role": "tool", "content": result}]

    def call(self, messages, tool_schemas, system):
        return StepResult(
            assistant_message={"role": "assistant", "content": "still working"},
            text="",
            tool_calls=[ToolCall(id="x", name="calculate", input={"expression": "1+1"})],
            stop_reason="tool_use",
        )


def _make_agent(fake_provider):
    settings = SimpleNamespace(max_agent_steps=3)
    agent = Agent.__new__(Agent)  # bypass __init__ (avoids needing an API key)
    agent.settings = settings
    agent.provider = fake_provider
    return agent


def test_agent_executes_tool_then_returns_answer():
    agent = _make_agent(FakeProviderToolThenAnswer())
    result = agent.run("what is 2+2?")

    assert result.answer == "The answer is 4."
    tool_calls = [s for s in result.trace if s["type"] == "tool_call"]
    tool_results = [s for s in result.trace if s["type"] == "tool_result"]
    assert len(tool_calls) == 1
    assert tool_calls[0]["name"] == "calculate"
    assert tool_results[0]["output"] == "4"


def test_agent_stops_at_max_steps():
    agent = _make_agent(FakeProviderInfiniteTools())
    result = agent.run("loop forever")

    assert "max steps" in result.answer.lower()
    tool_calls = [s for s in result.trace if s["type"] == "tool_call"]
    assert len(tool_calls) == 3  # bounded by max_agent_steps
