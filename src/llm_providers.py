"""
Provider adapters that normalize Anthropic and OpenAI tool-calling APIs
into a single interface the agent loop can drive without caring which
provider is behind it.

Each adapter works with *its own native* message format internally (since
Anthropic and OpenAI structure tool calls differently) but exposes the same
four methods:

    user_message(text)                          -> native message dict
    tool_result_messages(tool_call_id, name, result) -> list[native message dict]
    call(messages, tool_schemas)                -> StepResult
"""
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class StepResult:
    assistant_message: dict          # native message to append to history
    text: str                        # any text the model produced this step
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop_reason: str = "end"         # "tool_use" | "end"


class AnthropicAdapter:
    def __init__(self, api_key: str, model: str):
        import anthropic

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def user_message(self, text: str) -> dict:
        return {"role": "user", "content": text}

    def tool_result_messages(self, tool_call_id: str, name: str, result: str) -> list[dict]:
        return [
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_call_id,
                        "content": result,
                    }
                ],
            }
        ]

    def call(self, messages: list[dict], tool_schemas: list[dict], system: str) -> StepResult:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1500,
            system=system,
            messages=messages,
            tools=tool_schemas,
        )

        text_parts = []
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(ToolCall(id=block.id, name=block.name, input=block.input))

        assistant_message = {"role": "assistant", "content": response.content}
        stop_reason = "tool_use" if response.stop_reason == "tool_use" else "end"

        return StepResult(
            assistant_message=assistant_message,
            text="\n".join(text_parts),
            tool_calls=tool_calls,
            stop_reason=stop_reason,
        )


class OpenAIAdapter:
    def __init__(self, api_key: str, model: str):
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def user_message(self, text: str) -> dict:
        return {"role": "user", "content": text}

    def tool_result_messages(self, tool_call_id: str, name: str, result: str) -> list[dict]:
        return [
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": result,
            }
        ]

    @staticmethod
    def _to_openai_tools(tool_schemas: list[dict]) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["input_schema"],
                },
            }
            for t in tool_schemas
        ]

    def call(self, messages: list[dict], tool_schemas: list[dict], system: str) -> StepResult:
        full_messages = [{"role": "system", "content": system}] + messages
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            tools=self._to_openai_tools(tool_schemas),
        )
        choice = response.choices[0]
        msg = choice.message

        tool_calls = []
        if msg.tool_calls:
            import json

            for tc in msg.tool_calls:
                tool_calls.append(
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        input=json.loads(tc.function.arguments or "{}"),
                    )
                )

        assistant_message = {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in (msg.tool_calls or [])
            ],
        }

        stop_reason = "tool_use" if tool_calls else "end"

        return StepResult(
            assistant_message=assistant_message,
            text=msg.content or "",
            tool_calls=tool_calls,
            stop_reason=stop_reason,
        )


def build_provider(settings) -> "AnthropicAdapter | OpenAIAdapter":
    if settings.provider == "anthropic":
        return AnthropicAdapter(api_key=settings.anthropic_api_key, model=settings.model)
    if settings.provider == "openai":
        return OpenAIAdapter(api_key=settings.openai_api_key, model=settings.model)
    raise ValueError(f"Unknown provider: {settings.provider}")
