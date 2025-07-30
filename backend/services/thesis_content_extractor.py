import logging
import re
from typing import List, Optional

from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import traceable

from models.base import AuthorCreate, KeywordCreate, ReferenceCreate, ThesisCreate
from services.base_service import BaseService

# Setup logger
logger = logging.getLogger(__name__)


class ThesisContentExtractorService(BaseService):
    """基於多階段LLM的thesis內容提取服務

    採用三階段LLM處理流程：
    1. 內容清理與過濾 - 移除無關內容、頁眉頁腳、OCR錯誤等
    2. 格式修復與標準化 - 修復異常換行、清理無意義空格、統一編碼等
    3. 結構化資料提取 - 提取標題、作者、關鍵字、參考文獻等
    """

    def __init__(self):
        super().__init__()

        # 創建三個不同配置的LLM實例
        self._cleaning_llm = self._create_cleaning_llm()
        self._normalization_llm = self._create_normalization_llm()
        self._extraction_llm = self._create_extraction_llm()

        # 創建對應的解析器
        self._str_parser = StrOutputParser()
        self._extraction_parser = PydanticOutputParser(pydantic_object=ThesisCreate)

        # 創建各階段的prompt和chain
        self._cleaning_prompt = self._create_cleaning_prompt()
        self._normalization_prompt = self._create_normalization_prompt()
        self._extraction_prompt = self._create_extraction_prompt()

        self._cleaning_chain = (
            self._cleaning_prompt | self._cleaning_llm | self._str_parser
        )
        self._normalization_chain = (
            self._normalization_prompt | self._normalization_llm | self._str_parser
        )
        self._extraction_chain = (
            self._extraction_prompt | self._extraction_llm | self._extraction_parser
        )

        logger.info(
            "ThesisContentExtractorService initialized with multi-stage LLM processing"
        )

    def _create_cleaning_llm(self) -> ChatGoogleGenerativeAI:
        """創建用於內容清理的 LLM 實例"""
        return ChatGoogleGenerativeAI(
            temperature=0.1,  # 低溫度確保一致的清理效果
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
            max_retries=3,
        )

    def _create_normalization_llm(self) -> ChatGoogleGenerativeAI:
        """創建用於格式修復的 LLM 實例"""
        return ChatGoogleGenerativeAI(
            temperature=0.1,  # 低溫度確保格式一致性
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
            max_retries=3,
        )

    def _create_extraction_llm(self) -> ChatGoogleGenerativeAI:
        """創建用於結構化提取的 LLM 實例"""
        return ChatGoogleGenerativeAI(
            temperature=0.2,  # 稍高溫度提升智能理解能力
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
            max_retries=3,
        )

    def _create_cleaning_prompt(self) -> ChatPromptTemplate:
        """創建第一階段：內容清理的提示模板"""
        system_prompt = """你是一個專業的文檔內容清理專家，專門負責清理學術論文中的無關內容。

## 核心任務
從提供的原始markdown內容中移除無關和干擾性內容，保留論文的核心學術內容。

## 清理目標

### 需要移除的內容：
1. **頁眉頁腳信息**：
   - 頁碼（如 "第1頁"、"Page 1"、"1/10"）
   - 版權聲明（Copyright、©）
   - 大學/機構名稱在頁眉
   - 日期戳記
   - 網址鏈接（除非是參考文獻）

2. **OCR錯誤和垃圾內容**：
   - 隨機字符組合
   - 重複的特殊字符
   - 明顯的掃描錯誤
   - 不完整或破損的句子

3. **格式干擾**：
   - 過短的無意義行（少於3個字符）
   - 純數字行（非編號列表）
   - 空白行過多的情況

### 需要保留的內容：
1. **學術內容**：
   - 標題和副標題
   - 作者信息
   - 摘要、正文、結論
   - 圖表標題和說明
   - 參考文獻

2. **結構信息**：
   - Markdown格式標記
   - 列表和編號
   - 段落分隔

## 處理原則
- **保守清理**：有疑慮時保留內容而非刪除
- **保持結構**：維持原有的段落和章節結構
- **格式保持**：保留有效的markdown格式標記

## 輸出要求
返回清理後的markdown內容，移除無關內容但保持學術完整性。"""

        human_prompt = """請清理以下原始內容，移除無關的頁眉頁腳、OCR錯誤和垃圾內容，保留核心學術內容：

```markdown
{raw_content}
```

請提供清理後的內容："""

        return ChatPromptTemplate.from_messages(
            [("system", system_prompt), ("human", human_prompt)]
        )

    def _create_normalization_prompt(self) -> ChatPromptTemplate:
        """創建第二階段：文字正規化的提示模板"""
        system_prompt = """你是一個專業的文檔格式標準化專家，專門負責修復學術論文中因檔案轉換造成的格式問題。

## 核心任務
修復清理後的markdown內容中因檔案轉換過程造成的格式問題，重點解決異常換行和無意義空格問題。

## 主要修復目標

### 1. 異常換行修復：
- **段落內換行合併**：將同一段落中被錯誤分割的行重新合併
- **保留有意義的換行**：保持段落間、標題間、列表項間的正常換行
- **識別規則**：
  - 如果一行結束時沒有句號、問號、驚嘆號等句終標點，且下一行不是標題、列表項，應考慮合併
  - 保持markdown格式標記（# ## ### - * 1. 等）前後的換行
  - 保持代碼塊、公式、表格的格式完整性

### 2. 無意義空格清理：
- **中文字符間空格**：移除中文字符之間的無意義空格
- **英文單詞保護**：保持英文單詞間的正常空格
- **標點符號處理**：調整標點符號前後的空格（但不改變標點符號本身）
- **混合文本處理**：正確處理中英文混合段落的空格

### 3. 字符和編碼標準化：
- 統一Unicode編碼格式
- 標準化各種空白字符為標準空格
- 移除不可見字符和控制字符

### 4. Markdown格式優化：
- 確保標題前後有適當空行
- 標準化列表格式
- 保持代碼塊和公式的完整性
- 統一段落分隔格式

## 重要處理原則
- **保持原文語言特性**：不改變中文標點符號為英文標點符號
- **智能判斷**：根據上下文判斷換行和空格是否有意義
- **格式保持**：維持原有的邏輯結構和markdown格式
- **可讀性優化**：改善因轉換問題影響的可讀性

## 特別注意事項
- **不要改變標點符號的類型**：保持中文標點符號（，。；：等）不變
- **保護專有名詞**：英文專有名詞、縮寫、公式中的空格要保留
- **引用格式保護**：參考文獻、引用格式中的標點和空格要謹慎處理

## 輸出要求
返回修復後的markdown內容，解決轉換問題但保持原文的語言特性和學術完整性。"""

        human_prompt = """請對以下內容進行格式修復，重點解決異常換行和無意義空格問題，但保持原文的標點符號類型：

```markdown
{cleaned_content}
```

請提供修復後的內容："""

        return ChatPromptTemplate.from_messages(
            [("system", system_prompt), ("human", human_prompt)]
        )

    def _create_extraction_prompt(self) -> ChatPromptTemplate:
        """創建第三階段：結構化資料提取的提示模板"""
        system_prompt = """你是一個專業的學術論文內容分析專家，專門從markdown格式的文檔中提取結構化的論文資訊。

## 核心任務
從markdown內容中識別和提取以下信息，並嚴格按照指定格式輸出：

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

        human_prompt = """請分析以下已標準化的markdown內容，提取論文的結構化資訊。

## 分析目標
仔細閱讀內容，識別論文的各個組成部分，並按照規範格式提取信息。

## 標準化的 Markdown 內容
```markdown
{normalized_content}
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
        ).partial(format_instructions=self._extraction_parser.get_format_instructions())

    @traceable
    async def extract_thesis_content(
        self, markdown_content: str, filename: Optional[str] = None
    ) -> ThesisCreate:
        """使用多階段LLM處理從markdown內容中提取thesis結構化資料

        Args:
            markdown_content: 要分析的原始markdown內容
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

            logger.info(f"開始多階段LLM論文內容提取，文件名: {filename or 'unknown'}")

            # 階段1: LLM內容清理
            logger.info("階段1: LLM內容清理開始")
            cleaned_content = await self._llm_clean_content(markdown_content)
            logger.info(f"階段1完成 - 清理後內容長度: {len(cleaned_content)}")

            # 階段2: LLM文字正規化
            logger.info("階段2: LLM格式修復開始")
            normalized_content = await self._llm_normalize_content(cleaned_content)
            logger.info(f"階段2完成 - 格式修復後內容長度: {len(normalized_content)}")

            # 階段3: LLM結構化提取
            logger.info("階段3: LLM結構化提取開始")
            extracted_data = await self._llm_extract_structured_data(normalized_content)
            logger.info("階段3完成 - 結構化提取成功")

            # 後處理：確保標題不為空
            if not extracted_data.title or not extracted_data.title.strip():
                fallback_title = self._generate_fallback_title(filename)
                extracted_data.title = fallback_title
                logger.warning(f"使用備用標題: {fallback_title}")

            # 資料清理和驗證
            self._cleanup_extracted_data(extracted_data)

            logger.info(
                f"多階段LLM論文內容提取成功 - 標題: {extracted_data.title[:50]}..., "
                f"作者數: {len(extracted_data.authors)}, "
                f"關鍵字數: {len(extracted_data.keywords)}, "
                f"參考文獻數: {len(extracted_data.references)}"
            )

            return extracted_data

        except ValueError as e:
            logger.error(f"輸入驗證失敗: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"多階段LLM論文內容提取失敗: {str(e)}", exc_info=True)
            raise Exception(f"論文內容提取失敗: {str(e)}") from e

    async def _llm_clean_content(self, raw_content: str) -> str:
        """階段1: 使用LLM進行內容清理"""
        try:
            cleaned_content = await self._cleaning_chain.ainvoke(
                {"raw_content": raw_content}
            )
            return cleaned_content.strip()
        except Exception as e:
            logger.error(f"LLM內容清理失敗: {str(e)}")
            # 使用原始內容作為備用方案
            logger.warning("使用原始內容作為清理備用方案")
            return raw_content

    async def _llm_normalize_content(self, cleaned_content: str) -> str:
        """階段2: 使用LLM進行格式修復（專注於異常換行和無意義空格問題）"""
        try:
            normalized_content = await self._normalization_chain.ainvoke(
                {"cleaned_content": cleaned_content}
            )
            return normalized_content.strip()
        except Exception as e:
            logger.error(f"LLM格式修復失敗: {str(e)}")
            # 使用清理後的內容作為備用方案
            logger.warning("使用清理後內容作為格式修復備用方案")
            return cleaned_content

    async def _llm_extract_structured_data(
        self, normalized_content: str
    ) -> ThesisCreate:
        """階段3: 使用LLM進行結構化資料提取"""
        try:
            extracted_data = await self._extraction_chain.ainvoke(
                {"normalized_content": normalized_content}
            )
            return extracted_data
        except Exception as e:
            logger.error(f"LLM結構化提取失敗: {str(e)}")
            # 創建基本的備用資料結構
            logger.warning("創建基本備用資料結構")
            return ThesisCreate(
                title="提取失敗的論文",
                content=normalized_content,
                authors=[],
                keywords=[],
                references=[],
            )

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
                cleaned_authors.append(author)
        extracted_data.authors = cleaned_authors

        # 清理關鍵字
        cleaned_keywords = []
        for keyword in extracted_data.keywords:
            if keyword.name and keyword.name.strip():
                cleaned_keywords.append(keyword)
        extracted_data.keywords = cleaned_keywords

        # 清理參考文獻
        cleaned_references = []
        for reference in extracted_data.references:
            if reference.cite_key and reference.cite_key.strip():
                cleaned_references.append(reference)
        extracted_data.references = cleaned_references

        # 去重複處理
        self._deduplicate_authors(extracted_data.authors)
        self._deduplicate_keywords(extracted_data.keywords)
        self._deduplicate_references(extracted_data.references)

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

    def _deduplicate_authors(self, authors: List[AuthorCreate]) -> None:
        """去除作者列表中的重複項目"""
        if not authors:
            return

        seen_names = set()
        seen_emails = set()

        for author in authors:
            # 處理姓名重複
            original_name = author.name
            counter = 2
            while author.name in seen_names:
                author.name = f"{original_name}_{counter}"
                counter += 1
            seen_names.add(author.name)

            # 處理郵箱重複（保留第一個，後續設為 None）
            if author.email:
                if author.email in seen_emails:
                    author.email = None
                else:
                    seen_emails.add(author.email)

        logger.info(f"作者去重複處理完成，共處理 {len(authors)} 個作者")

    def _deduplicate_keywords(self, keywords: List[KeywordCreate]) -> None:
        """去除關鍵字列表中的重複項目"""
        if not keywords:
            return

        seen_names = set()
        unique_keywords = []

        for keyword in keywords:
            # 關鍵字名稱去重複（直接移除重複項）
            if keyword.name not in seen_names:
                seen_names.add(keyword.name)
                unique_keywords.append(keyword)

        # 更新原列表
        keywords.clear()
        keywords.extend(unique_keywords)

        logger.info(f"關鍵字去重複處理完成，保留 {len(keywords)} 個唯一關鍵字")

    def _deduplicate_references(self, references: List[ReferenceCreate]) -> None:
        """去除參考文獻列表中的重複項目"""
        if not references:
            return

        seen_cite_keys = set()

        for reference in references:
            # 處理 cite_key 重複
            original_cite_key = reference.cite_key
            counter = 2
            while reference.cite_key in seen_cite_keys:
                reference.cite_key = f"{original_cite_key}_{counter}"
                counter += 1
            seen_cite_keys.add(reference.cite_key)

        logger.info(f"參考文獻去重複處理完成，共處理 {len(references)} 個參考文獻")
