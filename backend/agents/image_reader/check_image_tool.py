from typing import TYPE_CHECKING

from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

from .helpers import get_image_base64

if TYPE_CHECKING:
    from agents.common.models import AgentModel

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
    context: str = "",
) -> str:
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    model: AgentModel = container.large_model()

    img = await get_image_base64(path_or_url=image_url)

    response = await model.ainvoke(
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

    return response.content
