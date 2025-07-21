import logging
import re
from typing import Optional

from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import traceable

from models.base import ThesisCreate
from services.base_service import BaseService

# Setup logger
logger = logging.getLogger(__name__)


class ThesisContentExtractorService(BaseService):
    """基於LLM的thesis內容提取服務

    從markdown格式的論文內容中智能提取結構化的論文資料，包括標題、作者、關鍵字、參考文獻等資訊。
    """

    def __init__(self):
        super().__init__()

        self._llm = self._create_llm()
        self._parser = self._create_parser()
        self._prompt = self._create_extraction_prompt()
        self._extraction_chain = self._create_extraction_chain()

        logger.info("ThesisContentExtractorService initialized with all components")

    def _create_llm(self) -> ChatGoogleGenerativeAI:
        """創建 LLM 實例"""
        llm = ChatGoogleGenerativeAI(
            temperature=0,  # 使用確定性輸出確保一致性
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
            max_retries=3,  # 增加重試機制
        )
        logger.info("LLM instance created for ThesisContentExtractor")
        return llm

    def _create_parser(self) -> PydanticOutputParser:
        """創建解析器"""
        parser = PydanticOutputParser(pydantic_object=ThesisCreate)
        logger.info("Parser created for ThesisContentExtractor")
        return parser

    def _create_extraction_chain(self):
        """創建提取鏈"""
        extraction_chain = self._prompt | self._llm | self._parser
        logger.info("Extraction chain created for ThesisContentExtractor")
        return extraction_chain

    def _create_extraction_prompt(self) -> ChatPromptTemplate:
        """創建用於內容提取的提示模板"""

        system_prompt = """你是一個專業的學術論文內容分析專家，專門從markdown格式的文檔中提取結構化的論文資訊。

## 核心任務
從提供的markdown內容中智能識別和提取以下信息，並嚴格按照指定格式輸出：

### 1. 論文標題 (title)
- **優先級順序**：
  1. 明確標記的論文標題（如 "# 標題" 或 "Title:" 後的內容）
  2. 文檔開頭的第一個一級標題 (# 標題)
  3. 文檔中最大的標題
  4. 檔案名相關信息
- **處理規則**：移除多餘的標記符號，保持簡潔明確

### 2. 論文內容 (content)
- **保持原始格式**：完整保留所有markdown格式，包括：
  - 標題結構 (# ## ###)
  - 列表格式 (- * 1.)
  - 代碼塊 (```)
  - 表格格式
  - 圖片引用 (![alt](url))
  - 數學公式 ($...$, $$...$$)
  - 引用塊 (>)
- **完整性要求**：包含摘要、正文、結論、附錄等所有部分

### 3. 作者信息 (authors)
- **識別位置**：
  - 標題下方的作者行
  - "作者"、"Author(s)"、"By" 等標記後的內容
  - 文檔開頭的署名信息
  - 頁腳或文檔末尾的作者信息
- **格式處理**：
  - 分離多個作者（用逗號、分號、"and"、"與" 等分隔）
  - 提取電子郵件地址（如果存在）
  - 移除機構名稱和職稱
- **輸出格式**：每個作者為 AuthorCreate 對象，包含 name 和可選的 email

### 4. 關鍵字 (keywords)
- **識別標記**：
  - "關鍵字"、"Keywords"、"關鍵詞"、"Key words"
  - "標籤"、"Tags"、"主題"、"Topics"
- **處理規則**：
  - 分離多個關鍵字（用逗號、分號、空格等分隔）
  - 移除多餘的空白和標點符號
  - 統一格式（首字母大寫或全小寫）
- **輸出格式**：每個關鍵字為 KeywordCreate 對象

### 5. 參考文獻 (references)
- **識別區域**：
  - "參考文獻"、"References"、"Bibliography"、"參考資料"
  - "參考"、"引用"、"Citations"
- **支持格式**：
  - APA 格式：Author, A. A. (Year). Title. Journal, Volume(Issue), pages.
  - IEEE 格式：[1] A. Author, "Title," Journal, vol. X, no. Y, pp. Z-W, Year.
  - MLA 格式：Author. "Title." Journal Volume.Issue (Year): pages.
  - 中文格式：作者. 標題[J]. 期刊名, 年份, 卷(期): 頁碼.
  - 網頁引用：含有 URL、DOI 的引用
- **提取信息**：
  - entry_type：自動判斷（article, book, inproceedings, misc等）
  - cite_key：基於標題生成簡化的引用鍵
  - title：文獻標題
  - author：作者姓名
  - year：發表年份
  - journal：期刊名稱
  - volume, number, pages：卷期頁信息
  - url：網址鏈接
  - note：其他備註信息

## 智能處理策略

### 多語言支持
- **中英文混合**：自適應識別中英文標記
- **繁簡轉換**：統一處理繁體和簡體中文
- **標點符號**：正確處理中英文標點符號差異

### 格式容錯
- **不規範格式**：自動修正常見的格式錯誤
- **缺失信息**：為缺失的必填字段提供合理預設值
- **重複內容**：自動去除重複的作者、關鍵字、參考文獻

### 內容完整性
- **保持結構**：維持原文的邏輯結構和層次
- **圖表處理**：保留圖片、表格、公式的引用和說明
- **鏈接保持**：保持內外部鏈接的完整性

## 特殊情況處理

### 1. 缺失標題
- 使用第一個標題或合理的預設值
- 不返回空字符串或 null

### 2. 無作者信息
- 返回空列表，不創建虛假作者

### 3. 無關鍵字
- 返回空列表，不強制提取

### 4. 無參考文獻
- 返回空列表，不創建虛假文獻

### 5. 內容格式混亂
- 盡可能保持原始格式
- 必要時進行最小化的格式修正

## 輸出要求
嚴格按照 ThesisCreate 模型格式輸出，確保：
- 所有必填字段都有值
- 列表字段使用正確的對象類型
- 字符串字段已去除首尾空白
- 數據格式符合後續處理要求

{format_instructions}"""

        human_prompt = """請分析以下markdown內容，提取論文的結構化資訊。

## 分析目標
仔細閱讀內容，識別論文的各個組成部分，並按照規範格式提取信息。

## Markdown 內容
```markdown
{markdown_content}
```

## 提取指導
1. **深度分析**：仔細分析內容結構和語義
2. **智能判斷**：根據上下文判斷各部分的性質
3. **格式保持**：維持markdown的原始格式
4. **信息完整**：確保提取信息的準確性和完整性
5. **容錯處理**：對缺失或不明確的信息提供合理處理

請基於以上要求提供提取結果："""

        return ChatPromptTemplate.from_messages(
            [("system", system_prompt), ("human", human_prompt)]
        ).partial(format_instructions=self._parser.get_format_instructions())

    @traceable
    async def extract_thesis_content(
        self, markdown_content: str, filename: Optional[str] = None
    ) -> ThesisCreate:
        """從markdown內容中提取thesis結構化資料

        Args:
            markdown_content: 要分析的markdown內容
            filename: 原始檔案名稱，用於補充信息

        Returns:
            ThesisCreate: 結構化的論文創建資料

        Raises:
            ValueError: 當內容為空或解析失敗時
            Exception: 其他處理錯誤
        """
        try:
            # 驗證輸入
            self._validate_input(markdown_content)

            logger.info(f"開始提取論文內容，文件名: {filename or 'unknown'}")

            # 使用LLM進行內容提取
            extracted_data: ThesisCreate = await self._extraction_chain.ainvoke(
                {"markdown_content": markdown_content}
            )

            # 後處理：確保標題不為空
            if not extracted_data.title or not extracted_data.title.strip():
                fallback_title = self._generate_fallback_title(filename)
                extracted_data.title = fallback_title
                logger.warning(f"使用備用標題: {fallback_title}")

            # 資料清理和驗證
            self._cleanup_extracted_data(extracted_data)

            # 直接返回 ThesisCreate，無需額外轉換
            logger.info(
                f"論文內容提取成功 - 標題: {extracted_data.title[:50]}..., "
                f"作者數: {len(extracted_data.authors)}, "
                f"關鍵字數: {len(extracted_data.keywords)}, "
                f"參考文獻數: {len(extracted_data.references)}"
            )

            return extracted_data

        except ValueError as e:
            logger.error(f"輸入驗證失敗: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"論文內容提取失敗: {str(e)}", exc_info=True)
            raise Exception(f"論文內容提取失敗: {str(e)}") from e

    def _validate_input(self, markdown_content: str) -> None:
        """驗證輸入參數"""
        if not markdown_content:
            raise ValueError("Markdown內容不能為None")

        if not markdown_content.strip():
            raise ValueError("Markdown內容不能為空")

        if len(markdown_content.strip()) < 10:
            raise ValueError("Markdown內容太短，至少需要10個字符")

    def _cleanup_extracted_data(self, extracted_data: ThesisCreate) -> None:
        """清理和驗證提取的資料"""
        # 清理作者資料
        cleaned_authors = []
        for author in extracted_data.authors:
            if author.name and author.name.strip():
                author.name = author.name.strip()
                # 清理電子郵件
                if author.email:
                    author.email = author.email.strip() or None
                cleaned_authors.append(author)
        extracted_data.authors = cleaned_authors

        # 清理關鍵字
        cleaned_keywords = []
        for keyword in extracted_data.keywords:
            if keyword.name and keyword.name.strip():
                keyword.name = keyword.name.strip()
                cleaned_keywords.append(keyword)
        extracted_data.keywords = cleaned_keywords

        # 清理參考文獻
        cleaned_references = []
        for reference in extracted_data.references:
            if reference.title and reference.title.strip():
                # 清理各個字段
                reference.title = reference.title.strip()
                if reference.author:
                    reference.author = reference.author.strip() or None
                if reference.journal:
                    reference.journal = reference.journal.strip() or None
                if reference.url:
                    reference.url = reference.url.strip() or None
                if reference.note:
                    reference.note = reference.note.strip() or None

                # 確保 cite_key 存在且合法
                if not reference.cite_key or not reference.cite_key.strip():
                    reference.cite_key = self._generate_cite_key(reference.title)

                cleaned_references.append(reference)
        extracted_data.references = cleaned_references

    def _generate_fallback_title(self, filename: Optional[str] = None) -> str:
        """生成備用標題"""
        if filename:
            # 移除副檔名並清理檔案名
            title = filename.rsplit(".", 1)[0]
            # 替換下劃線和破折號為空格
            title = title.replace("_", " ").replace("-", " ")
            # 移除多餘空白
            title = re.sub(r"\s+", " ", title)
            return title.strip() or "未命名論文"
        return "未命名論文"

    def _generate_cite_key(self, title: str) -> str:
        """為參考文獻生成cite key"""
        if not title:
            return "ref_unknown"

        # 簡化標題作為cite key
        # 移除特殊字符，保留字母數字和空格
        clean_title = re.sub(r"[^\w\s]", "", title.lower())
        # 分割單詞並取前三個
        words = clean_title.split()[:3]
        cite_key = "_".join(words) if words else "ref_unknown"

        # 限制長度並確保合法
        cite_key = cite_key[:50]
        return cite_key if cite_key else "ref_unknown"
