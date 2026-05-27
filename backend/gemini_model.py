"""
Gemini Chat Model — Custom LangChain-compatible wrapper around google-generativeai.
Uses structured text-based tool calling to avoid protobuf 'whichOneof' bug.
"""
import asyncio
import json
import re
from typing import Any, AsyncIterator, Iterator, Optional

import google.generativeai as genai
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import BaseTool


TOOL_CALL_SYSTEM = """
You have access to tools. When you need to use a tool, output exactly:

<TOOL_CALL>
{"name": "tool_name", "args": {"arg1": "value1"}}
</TOOL_CALL>

You may output multiple tool calls. After seeing tool results, provide your final answer.
Do NOT include tool calls in your final answer. Use the tools to gather information, then respond naturally.
"""


class GeminiChatModel(BaseChatModel):
    """LangChain-compatible Gemini chat model with text-based tool calling."""

    model_name: str = "gemini-2.5-flash"
    api_key: str = ""
    temperature: float = 0.2
    max_output_tokens: int = 2048
    system_prompt: str = ""

    _model: Any = None
    _bound_tools: list[BaseTool] = []
    _tool_descriptions: str = ""

    class Config:
        arbitrary_types_allowed = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        genai.configure(api_key=self.api_key, transport="rest")
        self._model = genai.GenerativeModel(
            self.model_name,
            system_instruction=self.system_prompt or None,
        )

    @property
    def _llm_type(self) -> str:
        return "gemini-chat"

    @property
    def _identifying_params(self) -> dict:
        return {"model": self.model_name}

    def _build_tool_prompt(self) -> str:
        """Build tool descriptions for the system prompt."""
        if not self._bound_tools:
            return ""

        lines = ["\n## Available Tools\n"]
        for tool in self._bound_tools:
            lines.append(f"### {tool.name}")
            if tool.description:
                lines.append(f"Description: {tool.description}")
            if tool.args_schema:
                schema = tool.args_schema.model_json_schema()
                props = schema.get("properties", {})
                required = schema.get("required", [])
                if props:
                    lines.append("Parameters:")
                    for name, info in props.items():
                        req = " (required)" if name in required else ""
                        typ = info.get("type", "any")
                        desc = info.get("description", "")
                        lines.append(f"  - {name}: {typ}{req} - {desc}")
            lines.append("")

        lines.extend([
            "## How to Use Tools",
            "When you need data, output:",
            "<TOOL_CALL>",
            '{"name": "tool_name", "args": {"param": "value"}}',
            "</TOOL_CALL>",
            "Call the tools, then provide your answer based on the results.",
        ])
        return "\n".join(lines)

    def _convert_messages(self, messages: list[BaseMessage]) -> list[dict]:
        """Convert LangChain messages to Gemini format."""
        history = []
        tool_section = self._build_tool_prompt()

        for i, msg in enumerate(messages):
            if isinstance(msg, SystemMessage):
                content = msg.content
                if tool_section and i == 0:
                    content = content + "\n" + tool_section
                history.append({"role": "user", "parts": [f"[System]: {content}"]})
                history.append({"role": "model", "parts": ["Understood."]})
            elif isinstance(msg, HumanMessage):
                history.append({"role": "user", "parts": [msg.content]})
            elif isinstance(msg, AIMessage):
                parts = []
                if msg.content:
                    parts.append(msg.content)
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        call_json = json.dumps({"name": tc["name"], "args": tc.get("args", {})})
                        parts.append(f"<TOOL_CALL>\n{call_json}\n</TOOL_CALL>")
                history.append({"role": "model", "parts": parts if parts else ["OK."]})
            elif isinstance(msg, ToolMessage):
                result = msg.content[:3000] if len(msg.content) > 3000 else msg.content
                history.append({"role": "user", "parts": [f"[Tool result for '{msg.name}']:\n{result}"]})
        return history

    def _parse_tool_calls(self, text: str) -> tuple[str, list[dict]]:
        """Parse tool calls from text output."""
        pattern = r"<TOOL_CALL>\s*(.*?)\s*</TOOL_CALL>"
        matches = re.findall(pattern, text, re.DOTALL)
        tool_calls = []

        for i, match in enumerate(matches):
            try:
                data = json.loads(match.strip())
                tool_calls.append({
                    "name": data["name"],
                    "args": data["args"],
                    "id": f"call_{i}",
                })
            except (json.JSONDecodeError, KeyError):
                pass

        # Clean text
        clean_text = re.sub(pattern, "", text, flags=re.DOTALL).strip()
        return clean_text, tool_calls

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: Optional[list[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs,
    ) -> ChatResult:
        """Generate response synchronously."""
        contents = self._convert_messages(messages)

        gen_config = {
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
        }

        response = self._model.generate_content(contents, generation_config=gen_config)
        text = response.text if hasattr(response, 'text') else ""

        clean_text, tool_calls = self._parse_tool_calls(text)

        ai_message = AIMessage(content=clean_text if clean_text else "")
        if tool_calls:
            ai_message.tool_calls = tool_calls
            if not clean_text:
                ai_message.content = ""

        return ChatResult(generations=[ChatGeneration(message=ai_message)])

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: Optional[list[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs,
    ) -> ChatResult:
        """Generate response asynchronously (delegates to sync via thread)."""
        return await asyncio.to_thread(self._generate, messages, stop, run_manager, **kwargs)

    def bind_tools(self, tools: list[BaseTool], **kwargs) -> "GeminiChatModel":
        """Bind tools to this model."""
        clone = self.__class__(
            model_name=self.model_name,
            api_key=self.api_key,
            temperature=self.temperature,
            max_output_tokens=self.max_output_tokens,
        )
        clone._bound_tools = tools
        return clone
