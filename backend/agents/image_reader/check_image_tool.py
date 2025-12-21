from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from agents.common.context import AgentContext

from .helpers import get_image_base64

CHECK_IMAGE_DESC = """\
Analyze image content using vision model for thesis compliance checking.

Use this tool when:
- Checking if image labels, annotations, or captions are correct
- Verifying image content matches its description in thesis
- Detecting visual elements (axes labels, legends, text in figures)
- Checking formatting requirements that require seeing the image

Args:
- image_url: Path or URL to the image
- request: What specifically to check (e.g., "Check if axis labels are in English")
- return_description: Expected format of the analysis result
- context: (optional) Background info to help interpret the image

Returns a text analysis describing findings based on the request.

Example usage:
  check_image_tool(
    image_url="/files/images/fig3-1.png",
    request="Check if all text in the figure is in English",
    return_description="List any non-English text found with locations",
    context="This is Figure 3-1 from the Results chapter"
  )

Limitations:
- For technical quality metrics (blur, noise), use `assess_image_quality_tool` instead
- Cannot modify images, only analyze them"""


@tool(description=CHECK_IMAGE_DESC)
async def check_image_tool(
    image_url: str,
    request: str,
    return_description: str,
    runtime: ToolRuntime[AgentContext],
    context: str = "",
) -> str:
    try:
        from containers import ApplicationContainer  # noqa: PLC0415

        container = ApplicationContainer()
        model_name: str = container.large_model_name()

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
            model = ChatGoogleGenerativeAI(
                model=model_name,
                api_key=runtime.context.api_key,
                temperature=0,
            )

            response = (
                await model.ainvoke(
                    [
                        SystemMessage(f"""\
You are a thesis image reviewer. Analyze the provided image and respond to the check request.

<task>
{request}
</task>

<context>
{context if context else "No additional context provided."}
</context>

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
                | StrOutputParser()
            )

            return response
        except Exception as e:
            return f"ERROR [Vision Analysis Failed]: The AI vision model encountered an error while analyzing the image. This could be due to API issues, service unavailability, or model processing errors. Technical details: {type(e).__name__}: {str(e)}"

    except Exception as e:
        return f"ERROR [Unexpected Tool Error]: An unexpected error occurred in the image checking process. Technical details: {type(e).__name__}: {e!s}"
