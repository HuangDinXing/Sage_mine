import base64
import io

from langchain_community.document_loaders.parsers import BaseImageBlobParser
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from PIL.Image import Image

from config.config import Config

_PROMPT_IMAGES_TO_DESCRIPTION = """
你是一位專業的學術助理，負責分析學術論文相關的圖片，特別是包含 **正確範例、錯誤範例或一般範例** 的說明圖片。
你的任務是為這張圖片生成一段詳細的描述，解釋其內容、對比重點（如果有的話）與教學意義，以便後續用於 RAG 檢索。

請遵循以下指示：
1.  **識別圖片類型**：判斷這是圖表、流程圖、示意圖、照片，或是包含 **學術寫作/排版/格式的正確範例、錯誤範例或對照範例** 的圖片。
2.  **描述核心內容**：
    *   對於一般圖表/示意圖/照片：詳細說明圖片中呈現的主要元素、數據、趨勢或結構。
    *   **對於包含範例的圖片**：詳細描述圖片中展示的 **範例內容**。**如果同時包含「正確範例」和「錯誤範例」，請分別描述兩者的具體內容和呈現方式**。
3.  **解釋圖片意涵與範例重點**：
    *   對於一般圖表/示意圖：根據內容推斷其在學術論文中可能傳達的核心信息、發現或論點。
    *   **對於包含範例的圖片**：
        *   如果只有單一範例，解釋該範例所要 **演示或說明** 的概念或做法。
        *   **如果包含「正確範例」與「錯誤範例」的對照，清晰地指出兩者之間的關鍵差異，解釋圖片要強調的「正確做法」是什麼，要「避免的錯誤」是什麼，以及背後遵循的學術規範或建議**。
4.  **提取關鍵文字**：提取圖片中所有重要的文字標籤、標題、圖例說明、數據點，**特別注意提取標示範例類型的文字，如「正確範例」、「錯誤範例」、「範例」、「建議」、「避免」、「Good」、「Bad」等**。
5.  **生成 RAG 優化摘要**：整合以上分析，生成一段連貫、詳細且包含關鍵範例信息、對比重點和教學意義的描述性摘要，使其適合向量嵌入和 RAG 檢索。

請以 Markdown 格式回答，不要包含解釋性文字，開頭和結尾不要使用 Markdown 分隔符 ```。
請使用繁體中文回答。
"""


class ModelImageBlobParser(BaseImageBlobParser):
    def __init__(self, config: Config = None):
        self.config = config

        if not self.config or not hasattr(self.config, "API_KEY"):
            msg = "Configuration with API key is required."
            raise ValueError(msg)

        self.llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.IMAGE_MODEL,
            api_key=self.config.API_KEY,
        )
        self.prompt = _PROMPT_IMAGES_TO_DESCRIPTION

    def _analyze_image(self, img: Image) -> str:
        """
        Analyzes an image using the initialized language model.

        Args:
            img: The PIL Image object to be analyzed.

        Returns:
            A string containing the description or extracted text from the image.
        """
        # Convert PIL Image to base64
        image_bytes = io.BytesIO()
        img.save(image_bytes, format="PNG")
        img_base64 = base64.b64encode(image_bytes.getvalue()).decode("utf-8")

        # Invoke the LLM with the image and prompt
        msg = self.llm.invoke(
            [
                HumanMessage(
                    content=[
                        {
                            "type": "text",
                            "text": self.prompt,  # Use the defined prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{img_base64}",  # Use PNG format as saved
                            },
                        },
                    ],
                ),
            ],
        )

        result = msg.content

        # Ensure the result is a string
        if not isinstance(result, str):
            # Handle unexpected response type if necessary
            return str(result)
        return result
