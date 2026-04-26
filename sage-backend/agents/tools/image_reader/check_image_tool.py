from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from agents.common.context import AgentContext
from agents.common.providers.factory import ModelFactory

from .helpers import get_image_base64

CHECK_IMAGE_DESC = """\
Analyzes an image with a vision model to answer a specific question about its visible content.

- `request`: what to check (e.g., "whether axis labels are in English")
- `return_description`: the shape the answer should take
- `context`: optional background that helps interpret the image\
"""


@tool(description=CHECK_IMAGE_DESC)
async def check_image_tool(  # noqa: PLR0911
    image_url: str,
    request: str,
    return_description: str,
    runtime: ToolRuntime[AgentContext],
    context: str = "",
) -> str:
    try:
        # Get provider config from context
        provider_config = runtime.context.user_config.provider_config
        if provider_config is None:
            return "ERROR [Configuration Error]: LLM provider not configured. Please set up your provider in settings."

        # Attempt to load the image
        try:
            img = await get_image_base64(path_or_url=image_url)
        except FileNotFoundError:
            return f"ERROR [Image Loading Failed]: The image file was not found at '{image_url}'. Please verify the image path is correct and the file exists."
        except PermissionError:
            return f"ERROR [Image Loading Failed]: No permission to access the image at '{image_url}'. Please check file permissions."
        except Exception as e:
            return f"ERROR [Image Loading Failed]: Could not load image from '{image_url}'. Technical details: {type(e).__name__}: {e!s}"

        # Attempt to invoke the vision model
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
            return f"ERROR [Vision Analysis Failed]: The AI vision model encountered an error while analyzing the image. This could be due to API issues, service unavailability, or model processing errors. Technical details: {type(e).__name__}: {e!s}"

    except Exception as e:
        return f"ERROR [Unexpected Tool Error]: An unexpected error occurred in the image checking process. Technical details: {type(e).__name__}: {e!s}"
