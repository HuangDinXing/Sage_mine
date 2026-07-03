from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.providers.capabilities import resolve_capabilities
from agents.common.providers.factory import ModelFactory

from ._loader import get_image_base64

CHECK_IMAGE_DESC = """\
Analyzes an image with a vision model to answer a specific question about its visible content. For sharpness or blur questions, use `assess_image_quality` instead.\
"""

_PROVIDER_UNCONFIGURED_MSG = "Error: LLM provider not configured."
_IMAGE_LOAD_FAILED_TMPL = "Error: failed to load image '{image_url}': {error}"
_VISION_FAILED_TMPL = "Error: vision model failed: {error}"
_NO_VISION_SUPPORT_TMPL = (
    "Error: the configured model '{model}' does not support image input; "
    "image analysis is unavailable. Continue the review using text only."
)

_SYSTEM_PROMPT_TEMPLATE = """\
You are a thesis image reviewer. Analyze the provided image and respond to the check request.

<task>
{request}
</task>{context_block}

<output_format>
{return_description}
</output_format>

<guidelines>
- Focus only on what is asked in the task
- Be specific: mention exact text, positions, or elements observed
- If something is unclear or not visible, state that explicitly
- Keep response concise and factual
</guidelines>"""


class CheckImageArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to analyze")
    request: str = Field(
        ...,
        description="The specific question to answer about the image's content",
    )
    return_description: str = Field(..., description="The shape the answer should take")
    context: str = Field(
        default="",
        description="Optional background that helps interpret the image",
    )


def _build_system_prompt(request: str, return_description: str, context: str) -> str:
    context_block = f"\n\n<context>\n{context}\n</context>" if context else ""
    return _SYSTEM_PROMPT_TEMPLATE.format(
        request=request,
        context_block=context_block,
        return_description=return_description,
    )


@tool(description=CHECK_IMAGE_DESC, args_schema=CheckImageArgs)
async def check_image(
    image_url: str,
    request: str,
    return_description: str,
    runtime: ToolRuntime[AgentContext],
    context: str = "",
) -> str:
    provider_config = runtime.context.user_config.provider_config
    if provider_config is None:
        return _PROVIDER_UNCONFIGURED_MSG

    # Fail fast (with an agent-readable message) when the model is known to
    # lack vision, so one image check doesn't burn a failing API round-trip;
    # unknown capability falls through to the try/except below.
    capabilities = resolve_capabilities(
        provider_config.provider,
        provider_config.chat_model_small,
    )
    if capabilities is not None and capabilities.supports_vision is False:
        return _NO_VISION_SUPPORT_TMPL.format(model=provider_config.chat_model_small)

    try:
        img = await get_image_base64(path_or_url=image_url)
    except Exception as e:
        return _IMAGE_LOAD_FAILED_TMPL.format(image_url=image_url, error=e)

    try:
        model = ModelFactory.create_chat_model(config=provider_config, size="small")
        chain = model | StrOutputParser()
        return await chain.ainvoke(
            [
                SystemMessage(
                    _build_system_prompt(request, return_description, context)
                ),
                HumanMessage(
                    content=[{"type": "image_url", "image_url": {"url": img}}],
                ),
            ],
        )
    except Exception as e:
        return _VISION_FAILED_TMPL.format(error=e)
