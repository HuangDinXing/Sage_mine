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
