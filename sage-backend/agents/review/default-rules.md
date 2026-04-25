<rules>

<rule>
<name>字體格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
1. 內文的字體大小統一。
2. 內文字型一律使用標楷體(中文)\Times New Roman(英文)。
3. 數學符號字型不限制，但須統一。
</description>
</rule>

<rule>
<name>圖片規範</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
1. 圖片內容不能模糊，可以接受中等畫質。
2. 架構圖不能只有單純的圖形，而沒有標示文字說明。
3. 圖片要容易閱讀，不能讓讀者看不懂。
4. 圖片中的內容大小不能占比太小。
</description>
</rule>

<rule>
<name>圖片格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
1. 圖片的下方都需要有編號以及解釋。
2. 圖片附近的上下文要有對圖片的解釋或說明。
</description>
</rule>

<rule>
<name>數學公式格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
1. 數學公式需要有編號。
2. 數學公式附近的上下文要有對該公式的解釋或說明。
3. 數學公式中禁止自行定義已有公認標準的符號。
</description>
</rule>

<rule>
<name>表格格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
1. 表格上方需要有編號。
2. 表格附近的上下文要有對該表格的解釋或說明。
</description>
</rule>

<rule>
<name>Reference格式</name>
<scope>參考文獻, References</scope>
<description>
檢查參考文獻必須符合 IEEE 格式規範。
若使用者使用 APA、自創格式或其他格式，視為違反規則。
</description>
</rule>

<rule>
<name>引用格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
規範內文引用 (In-text Citation) 的格式與撰寫方式：
1. **引用標註格式**：
   - 強制使用 IEEE 格式，並注意 Markdown 語法規範。
   - IEEE 格式：使用半形方括號標註編號，如 `[1]`、`[1, 3]`。
   - 禁止使用 APA 格式（如 `(Chen, 2020)`）或其他格式。
   - 引用標註風格必須整篇統一，且與 Reference List 格式一致。
2. **多作者引用寫法**：
   - 當文句中提及參考文獻作者時，若有多位作者，必須在第一作者後加上「等人」（中文）或「et al.」（英文）。
   - 嚴禁僅列出第一作者而省略後綴。例如：若文獻 [1] 由 Bob 等多位作者撰寫，應寫為「Bob 等人 [1] 提出了...」，不可寫為「Bob 提出了...」。
</description>
</rule>

<rule>
<name>用詞格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
規範專有名詞與縮寫的使用邏輯：
1. **縮寫定義原則**：所有英文縮寫（Acronyms）在文中第一次出現時，必須明確列出全名（Full Spell-out）並以括號標註縮寫。例如：「卷積神經網路 (Convolutional Neural Networks, CNN)」。
2. **一致性原則**：一旦定義了縮寫（如 CNN），後續內文應統一使用該縮寫，不應再混用全名或中文譯名。
3. **大小寫規範**：專有名詞的英文大小寫（Case Sensitivity）在全文中必須保持一致（例如：不能混用 "YOLO", "Yolo", "yolo"）。
</description>
</rule>

<rule>
<name>標點符號格式</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
當在內文中需要為專有名詞補充英文說明時，必須遵守以下一致性規範：
1. **括號種類統一**：全篇論文需統一使用「半形括號 `()`」或「全形括號 `（）`」，嚴禁混用。
2. **空白間隔統一**：若是使用半形括號，建議在左括號前加上一個半形空白；若是全形括號則通常不加空白。整篇論文的空白規則必須一致。
3. **括號內英文字型統一**：括號內的英文專有名詞，其首字母大寫慣例（Capitalization）須保持一致（例如：全部使用 Title Case），不可有的全小寫、有的首字大寫、或混雜使用。
</description>
</rule>

<rule>
<name>表格位置</name>
<scope>整篇論文, Whole Thesis</scope>
<description>表格不能跨頁。</description>
</rule>

<rule>
<name>段落分配</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
確保段落結構具備學術嚴謹性，避免結構破碎或閱讀疲勞：
1. **禁止單句成段 (No Single-Sentence Paragraphs)**：學術論文的段落應由「主題句 (Topic Sentence)」與「支持句 (Supporting Sentences)」組成，嚴禁出現只有一句話的孤立段落（除非是條列式項目的引言）。
2. **避免長篇文字牆 (Avoid Walls of Text)**：若單一段落涵蓋了多個轉折邏輯（例如同時包含優點與缺點，或混合了多個不相關的實驗步驟），應適當拆分為不同段落以利閱讀。
</description>
</rule>

<rule>
<name>條列式呈現說明步驟</name>
<scope>整篇論文, Whole Thesis</scope>
<description>
當需要描述一系列具有順序性或邏輯步驟的說明時，必須使用「數字條列式（Ordered List）」呈現，以提升閱讀清晰度。
1. **使用情境**：實驗設置步驟、演算法流程、系統操作流程等具有先後順序的內容。
2. **格式要求**：使用 `1.`, `2.`, `3.` 等數字編號開頭，而非使用無序符號（如圓點、破折號）。
</description>
</rule>

<rule>
<name>目錄編號格式要一致</name>
<scope>整篇論文, Whole Thesis</scope>
<description>目錄的標號跟內文中的章節編號必須一致。</description>
</rule>

<rule>
<name>研究背景規範</name>
<scope>緒論, Introduction</scope>
<description>
1. **章節結構**：在緒論章節中，必須明確包含名為「研究背景」或類似名稱的獨立子章節。
2. **內容要求**：
   - 必須具體說明該領域當前遭遇的困難與挑戰 (Challenges)。
   - 禁止僅使用籠統的敘述（如「這項任務很具挑戰性」）帶過，必須深入解釋「為什麼」具挑戰性（例如：因光影變化複雜、資料樣本稀缺、或特徵難以提取等具體原因）。
   - 需提供充分的背景脈絡，建立從「應用場景」到「具體難點」的邏輯連結，以支持後續的研究動機。
</description>
</rule>

<rule>
<name>研究動機規範</name>
<scope>緒論, Introduction</scope>
<description>
1. 在緒論章節中，必須包含「研究動機」子章節。
2. 在研究動機章節中，必須清楚說明現在方法的限制。
</description>
</rule>

<rule>
<name>問題定義規範</name>
<scope>緒論, Introduction</scope>
<description>
1. 在緒論章節中，必須包含「問題定義」子章節。
2. 問題定義中的描述需要精確，不能出現誤導或模糊的敘述。
</description>
</rule>

<rule>
<name>研究貢獻規範</name>
<scope>緒論, Introduction</scope>
<description>
區分「方法論貢獻 (Methodological Contribution)」與「實證證據 (Empirical Evidence)」，並嚴格禁止將量化指標直接列為條列式貢獻之一：
1. **貢獻定義**：貢獻必須是關於「提出了什麼新機制、新架構、新模組、或新資料集」。例如：「提出了一種基於注意力機制的特徵融合模組」。
2. **證據區隔**：量化指標（Metrics，如 Accuracy 提升 5%、FPS 達到 30）僅能作為「支持貢獻的證據」，不得直接作為獨立的貢獻點列出。
3. **錯誤範例**：禁止寫「本研究的貢獻是達到了 99% 準確率」。正確寫法應由方法出發，如「提出 X 方法，經實驗證實可將準確率提升至 99%」。
</description>
</rule>

<rule>
<name>說明相關研究的缺點或好處</name>
<scope>相關研究, Related Work</scope>
<description>在相關研究章節中，介紹每一篇相關研究後，必須補充說明其缺點、限制，或對本研究的好處。</description>
</rule>

<rule>
<name>相關研究要引用論文</name>
<scope>相關研究, Related Work</scope>
<description>
嚴格執行「有主張必有引用 (Citation for Claims)」的原則：
1. **技術名稱引用**：當提及特定的演算法名稱（如 YOLO, Transformer）、架構或現有技術時，必須在該語句或段落中加上引用標註。
2. **比較對象引用**：當描述「現有方法的限制」或「前人的研究成果」時，必須明確引用具體的文獻來源，禁止使用模糊的主詞（如「許多研究指出...」而無引用）。
3. **禁止空泛描述**：不可僅單純描述一項技術的原理（如教科書式的解釋），除非該解釋伴隨著對原始論文的引用與評論。
</description>
</rule>

<rule>
<name>解決方案章節要先講動機靈感與大綱</name>
<scope>解決方案, Proposed Method</scope>
<description>在解決方案章節的開頭，必須先說明方法的核心動機、設計靈感，並描述這章節的大鋼。</description>
</rule>

<rule>
<name>解決方案章節編排要對應流程圖或架構圖</name>
<scope>解決方案, Proposed Method</scope>
<description>
解決方案章節的撰寫結構必須與系統流程圖或架構圖保持嚴格的對應關係（Isomorphic Structure）：
1. **結構一致性**：文中的子章節順序，應與流程圖中的資料流向或處理步驟順序完全一致。
2. **標題對應**：子章節的標題應能對應到流程圖中的關鍵模組名稱。
3. **禁止邏輯跳躍**：不可在尚未介紹前置模組（流程圖上游）的情況下，先跳躍撰寫後端模組的章節。
</description>
</rule>

<rule>
<name>解決方案流程圖或架構圖要對應問題定義</name>
<scope>解決方案, Proposed Method</scope>
<description>流程圖或架構圖的輸入、輸出、處理過程，要符合問題定義章節中的描述。</description>
</rule>

<rule>
<name>解決方案流程圖不包含實驗設計</name>
<scope>解決方案, Proposed Method</scope>
<description>流程圖或架構圖中不應該包含跟實驗設計有關的模組。</description>
</rule>

<rule>
<name>解決方案的每個子章節開頭要說明設計原因</name>
<scope>解決方案, Proposed Method</scope>
<description>在解決方案章節中，描述方法中的每一個步驟或模組的子章節，開頭都必須解釋其設計原因與預期達成的目的，避免只描述流程，而不解釋「為什麼這麼設計」。</description>
</rule>

<rule>
<name>提及公式時列出完整公式</name>
<scope>解決方案, Proposed Method</scope>
<description>
當文中使用文字提及特定數學概念、損失函數 (Loss Function) 或演算法計算步驟時，必須展現完整的數學定義：
1. **Explicit Formulation**：禁止僅用文字描述計算邏輯（例如：「我們計算了兩者的均方差」），必須明確列出對應的數學公式（使用 LaTeX 區塊 `$$...$$`）。
2. **Contextual Proximity**：提及該數學概念的文字敘述應與其公式緊鄰，確保讀者能即時對照理解，避免概念與定義分離過遠。
</description>
</rule>

<rule>
<name>實驗設計章節開頭必須說明各實驗目的與差異</name>
<scope>實驗設計, Experiments</scope>
<description>在實驗設計章節的開頭，必須總覽所有實驗，並說明每一個實驗的具體目的與設計上的差異。</description>
</rule>

<rule>
<name>資料集規範</name>
<scope>實驗設計, Experiments</scope>
<description>
1. 在實驗設計章節中，必須詳細說明所使用資料集的特性，例如訓練/測試資料量等。
2. 資料集統一寫在同一個章節。
3. 比較的資料集之間數量要平均，不能相差過大。
</description>
</rule>

<rule>
<name>實驗設計要對應問題定義</name>
<scope>實驗設計, Experiments, 問題定義</scope>
<description>
實驗設計必須嚴格驗證「問題定義」中提出的所有目標與約束條件（Claim-Evidence Alignment）：
1. **逐項驗證**：若問題定義中宣稱了解決某項特定挑戰（如：輕量化、少樣本學習、抗噪能力），則實驗章節必須包含對應的量化實驗或比較分析。
2. **完整性檢查**：禁止出現「問題定義承諾了 A、B、C，但實驗只驗證了 A 和 B」的情況。缺少的驗證項目視為邏輯漏洞。
3. **指標對應**：所使用的評估指標（Metrics）必須能直接反映問題定義中的目標（例如：若強調「即時性」，則必須包含 FPS 或 Inference Time 的測試）。
</description>
</rule>

<rule>
<name>比較執行速度需放上硬體資訊</name>
<scope>實驗設計, Experiments</scope>
<description>若與他人的實驗結果比較時，必須明確列出本研究使用的硬體設備資訊（CPU、GPU 型號等），以確保比較公平性。如果是重現別人的實驗結果來比較則不用。</description>
</rule>

<rule>
<name>實驗呈現的順序</name>
<scope>實驗設計, Experiments</scope>
<description>第一個實驗應呈現整體方法與SOTA的比較結果，如消融實驗等的比較應安排在後面。</description>
</rule>

<rule>
<name>完整描述比較對象</name>
<scope>實驗設計, Experiments</scope>
<description>在實驗設計章節中要明確、詳細的描述或定義比較的對象。</description>
</rule>

<rule>
<name>實驗結果討論與延伸</name>
<scope>實驗設計, Experiments</scope>
<description>
針對實驗數據必須進行深入的「歸因分析 (Reasoning & Attribution)」，禁止僅進行「數據複述」：
1. **歸因要求**：對於每一個關鍵的實驗結果（無論是優於用是劣於 SOTA），都必須解釋「為什麼」會產生這樣的結果（例如：受益於某個模組的特徵提取能力）。
2. **禁止純描述**：禁止只寫「我們的方法達到 90%，比其他方法高 2%」就結束。必須接著寫「這顯示了...」或「這是因為...」。
3. **延伸意義**：討論該結果對實際應用場景的意義（例如：速度提升意味著可部署於邊緣裝置）。
</description>
</rule>

<rule>
<name>實驗設計要提及實驗次數</name>
<scope>實驗設計, Experiments</scope>
<description>所有的量化數據需要說明清楚是執行了幾次後的結果。</description>
</rule>

<rule>
<name>結論與展望必須交代方法限制與副作用</name>
<scope>結論與未來展望, Conclusion and Future Work</scope>
<description>在結論與未來展望章節中，除了總結貢獻外，必須補充說明本研究方法需要注意的限制與可能的副作用。</description>
</rule>

<rule>
<name>說明最具貢獻與效果的關鍵模組</name>
<scope>結論與未來展望, Conclusion and Future Work</scope>
<description>在結論與未來展望章節中，要說明哪個模組或方法最具貢獻與效果。</description>
</rule>

</rules>
