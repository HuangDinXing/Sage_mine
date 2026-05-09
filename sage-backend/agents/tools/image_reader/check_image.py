from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.providers.factory import ModelFactory

from .helpers import get_image_base64

CHECK_IMAGE_DESC = """\
Analyzes an image with a vision model to answer a specific question about its visible content. For sharpness or blur questions, use `assess_image_quality` instead.\
"""


class CheckImageArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to analyze")
    request: str = Field(
        ..., description="The specific question to answer about the image's content",
    )
    return_description: str = Field(..., description="The shape the answer should take")
    context: str = Field(
        default="", description="Optional background that helps interpret the image",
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
        return "Error: LLM provider not configured."

    try:
        img = await get_image_base64(path_or_url=image_url)
    except FileNotFoundError:
        return f"Error: image not found at '{image_url}'."
    except PermissionError:
        return f"Error: no permission to read image at '{image_url}'."
    except Exception as e:
        return f"Error: failed to load image '{image_url}': {e!s}"

    try:
        model = ModelFactory.create_chat_model(
            config=provider_config,
            size="small",
        )

        context_block = f"\n\n<context>\n{context}\n</context>" if context else ""
        chain = model | StrOutputParser()
        return await chain.ainvoke(
            [
                SystemMessage(f"""\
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
</guidelines>"""),
                HumanMessage(
                    content=[
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": img,
                            },
                        },
                    ],
                ),
            ],
        )
    except Exception as e:
        return f"Error: vision model failed: {e!s}"
