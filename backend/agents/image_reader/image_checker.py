from langchain_core.messages import HumanMessage, SystemMessage

from agents.common.models import AgentModel
from agents.image_reader.image_reader import ImageReader
from utils.error_handler import handle_errors


class ImageChecker:
    def __init__(self, model: AgentModel, image_reader: ImageReader):
        self.__model = model
        self.__image_reader = image_reader

    @handle_errors(default_message="檢查圖片時發生未預期的錯誤")
    async def check_image(
        self,
        image_url: str,
        request: str,
        context: str,
        return_description: str,
    ) -> str:
        img = await self.__image_reader.get_image_by_path(
            path_or_url=image_url,
        )

        system_prompt = SystemMessage(f"""# 角色: 論文圖片檢查專家

你是一位專業的學術論文審查專家, 專門負責檢查論文中的圖片是否符合要求。

## 檢查要求
{request}

## 上下文資訊
{context}

## 預期的回傳資訊描述
{return_description}

## 輸出規則
請仔細分析圖片, 並提供清晰、具體的評估結果。你的回答應該:
1. 直接針對「檢查要求」進行評估
2. 考慮「上下文資訊」中提供的背景
3. 請依照「預期的回傳資訊描述」來組織你的回答

請開始你的分析:""")

        message = HumanMessage(
            content=[
                {
                    "type": "image_url",
                    "image_url": {
                        "url": img,
                    },
                },
            ],
        )

        response = await self.__model.ainvoke([system_prompt, message])

        return response.content
