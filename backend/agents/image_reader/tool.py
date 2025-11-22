from langchain_core.tools import tool


@tool(parse_docstring=True)
async def check_image_tool(
    image_url: str,
    request: str,
    return_description: str,
    context: str = "",
) -> str:
    """檢查論文中圖片是否符合要求。

    使用時機:
        - 當你需要確認圖片是否符合要求時使用。

    Args:
        image_url: 圖片的 URL 位址。
        request: 對圖片的檢查要求。
        return_description: 預期的回傳資訊描述, 說明你希望得到什麼樣的分析結果。
        context: 與論文或檢查要求有關的上下文資訊, 幫助判斷, 若無可不填。

    Returns:
        str: LLM 分析結果的字串描述。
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
async def assess_image_quality_tool(image_url: str) -> dict:
    """評估圖片的清晰度與品質。

    使用時機:
        - 當你需要檢查論文中圖片的清晰度時使用。

    Args:
        image_url: 圖片的 URL 位址。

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

    img = await image_reader.get_image_as_numpy(image_url)

    return assessor.evaluate(img)
