from typing import Annotated, Any

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState


@tool(parse_docstring=True)
async def check_image_tool(
    image_url: str,
    request: str,
    return_description: str,
    context: str = "",
) -> str:
    """使用視覺模型檢查論文中的圖片內容。

    此工具會將圖片傳送給另一個具有視覺能力的 LLM 進行分析。
    你無法直接看到圖片，必須透過此工具來「委託」視覺模型檢查圖片。
    因此，你需要提供完整的上下文資訊，讓視覺模型能夠準確判斷。

    使用時機:
        - 需要檢查圖片的視覺內容（如：圖表類型、文字清晰度、格式規範）
        - 需要驗證圖片是否符合特定要求

    Args:
        image_url: 圖片的 URL 位址。
        request: 明確說明要檢查的項目，就像你在指導另一個人看圖片。應包含：
                - 要檢查的具體項目（如：「檢查圖片是否包含標題」）
                - 判斷標準（如：「標題應位於圖片上方且使用黑體字」）
        return_description: 清楚描述你需要什麼格式的回覆。
        context: 視覺模型只能看到圖片，無法存取論文其他內容，請務必提供足夠的 context 讓它能做出正確判斷。建議包含：
                - 相關的論文規則或要求的完整描述
                - 圖片在論文中的位置和周圍文字
                - 該章節的主題和目的
                - 任何相關的格式規範

    Returns:
        str: 視覺模型的分析結果。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    image_checker = container.image_checker()

    return await image_checker.check_image(
        image_url=image_url,
        request=request,
        context=context,
        return_description=return_description,
    )


@tool(parse_docstring=True)
async def assess_image_quality_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict:
    """評估圖片的清晰度與品質。

    使用時機:
        - 當你需要檢查論文中圖片的清晰度時使用。

    Args:
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        dict: 品質評估結果，包含以下欄位:
            - piqe_score (float): PIQE 品質分數，範圍 0-100，越低表示品質越好。
            - brisque_score (float): BRISQUE 品質分數，範圍 0-100，越低表示品質越好。
            - cpbd_score (float): CPBD 清晰度分數 (歸一化後)，範圍 0-100，越低表示清晰度越好。
            - clarity_level (str): 清晰度等級，可能值為 "Clear" (清晰)、"Medium" (中等) 或 "Blurry" (模糊)。
            - interpretation (str): 結果詮釋說明，描述圖片品質對印刷的影響。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    assessor = container.image_quality_assessor()
    image_reader = container.image_reader()

    image_url = state.get("image_url")

    img = await image_reader.get_image_as_numpy(image_url)

    return assessor.evaluate(img)
