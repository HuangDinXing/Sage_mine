<rules>

<rule>
<name>字體格式</name>
<scope>整篇論文</scope>
<description>
1. 內文的字體大小統一。
2. 內文字型一律使用標楷體(中文)\Times New Roman(英文)。
3. 數學符號字型不限制，但須統一。
</description>
</rule>

<rule>
<name>圖片規範</name>
<scope>整篇論文</scope>
<description>
1. 圖片內容不能模糊，可以接受中等畫質。
2. 架構圖不能只有單純的圖形，而沒有標示文字說明。
3. 圖片要容易閱讀，不能讓讀者看不懂。
4. 圖片中的內容大小不能占比太小。
</description>
</rule>

<rule>
<name>圖片格式</name>
<scope>整篇論文</scope>
<description>
1. 圖片的下方都需要有編號以及解釋。
2. 圖片附近的上下文要有對圖片的解釋或說明。
</description>
</rule>

<rule>
<name>數學公式格式</name>
<scope>整篇論文</scope>
<description>
1. 數學公式需要有編號。
2. 數學公式附近的上下文要有對該公式的解釋或說明。
3. 若有公認或標準的數學符號，禁止自行定義。
</description>
</rule>

<rule>
<name>表格格式</name>
<scope>整篇論文</scope>
<description>
1. 表格上方需要有編號。
2. 表格附近的上下文要有對該表格的解釋或說明。
</description>
</rule>

<rule>
<name>Reference格式</name>
<scope>參考文獻</scope>
<description>
檢查參考文獻必須符合 IEEE 格式規範。
若使用者使用 APA、自創格式或其他格式，視為違反規則。
</description>
</rule>

<rule>
<name>引用格式</name>
<scope>整篇論文</scope>
<description>
規範內文引用 (In-text Citation) 的格式與撰寫方式：
1. **引用標註格式**：
   - 強制使用 IEEE 格式，並注意 Markdown 語法規範。
   - IEEE 格式：使用半形方括號標註編號，如 `[1]`、`[1, 3]`。
   - 禁止使用 APA 格式（如 `(Chen, 2020)`）或其他格式。
   - 引用標註風格必須整篇統一，且與 Reference List 格式一致。
2. **多作者引用寫法**：
   - 當文句中提及參考文獻作者時，若有多位作者，必須在第一作者後加上「等人」。
</description>
<example>
<wrong-example>
在2021年，Bob 提出了... (若該文獻有多位作者)
</wrong-example>
<correct-example>
在2021年，Bob 等人提出了... (對應引用標註如：Bob 等人 [1])
</correct-example>
</example>
</rule>

<rule>
<name>用詞格式</name>
<scope>整篇論文</scope>
<description>
1. 內文中專有名詞的英文大小寫須一致。
2. 禁止出現不明確或未定義的用詞。
</description>
</rule>

<rule>
<name>標點符號格式</name>
<scope>整篇論文</scope>
<description>
當需要補充英文專有名詞時，確保整篇論文括號使用一致。
</description>
<example>
- 錯誤(括號內字型不一致)：
...會加入卷積層 (Convolutional Layer) 以及的池化層 (maxpooling layer)...

- 錯誤(括號同時有半形及全形)：
...會加入卷積層 （Convolutional Layer） 以及的池化層 (Maxpooling Layer)...

- 正確：
...會加入卷積層 (Convolutional Layer) 以及的池化層 (Maxpooling Layer)...
</example>

</rule>

<rule>
<name>表格位置</name>
<scope>整篇論文</scope>
<description>
表格不能跨頁。
</description>
</rule>

<rule>
<name>段落分配</name>
<scope>整篇論文</scope>
<description>確保內文段落適當，防止太少或太多。</description>
</rule>

<rule>
<name>條列式呈現說明步驟</name>
<scope>整篇論文</scope>
<description>使用數字條列式呈現說明步驟。</description>
<example>
1. step1...
2. step2...
3. step3...
<example>
</rule>

<rule>
<name>目錄編號格式要一致</name>
<scope>整篇論文</scope>
<description>目錄的標號跟內文中的章節編號必須一致。</description>
</rule>

<rule>
<name>研究背景規範</name>
<scope>緒論</scope>
<description>
1. 在緒論章節中，必須包含「研究背景」子章節。
2. 在研究背景章節中，必須清楚說明當前存在的具體挑戰。
</description>
<example>
<wrong-example>
在工業場域中，針織布的瑕疵檢測是一個重要的任務...這給針織布瑕疵檢測帶來了＂挑戰＂。
</wrong-example>
<correct-example>
在工程場域中，針織布的瑕疵檢測是一個重要的任務...＂因為不同類型的針織不可能有不同的瑕疵樣態，而需要採取不同的策略＂。
</correct-example>
<explanation>
- 沒有說明清楚為什麼有不同的樣態會給瑕疵檢測帶來挑戰。
</explanation>
</example>
</rule>

<rule>
<name>研究動機規範</name>
<scope>緒論</scope>
<description>
1. 在緒論章節中，必須包含「研究動機」子章節。
2. 在研究動機章節中，必須清楚說明現在方法的限制。
</description>
</rule>

<rule>
<name>問題定義規範</name>
<scope>緒論</scope>
<description>
1. 在緒論章節中，必須包含「問題定義」子章節。
2. 問題定義中的描述需要精確，不能出現誤導或模糊的敘述。
</description>
</rule>

<rule>
<name>研究貢獻規範</name>
<scope>緒論</scope>
<description>
1. 在緒論章節中，必須包含「研究貢獻」子章節。
2. 貢獻是指「提出了什麼新東西」（例如：改善的模型或方法）。
3. Metrics不能作為貢獻，Metrics只能是支持貢獻的證據。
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
<description>相關研究章節中，所有內容或技術，都要引用相關的學術論文，請勿單純的描述技術。</description>
</rule>

<rule>
<name>解決方案章節要先講動機靈感與大綱</name>
<scope>解決方案, Proposed Method</scope>
<description>在解決方案章節的開頭，必須先說明方法的核心動機、設計靈感，並描述這章節的大鋼。</description>
</rule>

<rule>
<name>解決方案章節編排要對應流程圖或架構圖</name>
<scope>解決方案, Proposed Method</scope>
<description>解決方案的章節編排順序需與流程圖或架構圖相同。</description>
<example>
**目錄**
...
3-1 資料前處理
- 3-2 合成影像組成
    - 3-2.1 影像指引生成器
    - 3-2.2 基本單元影像生成器
- 3-3 合成影像修正
...

**流程圖**

```mermaid
graph TD
    A((fa:fa-user)) --> B[Data Preprocessing]
    B --> C[/Normal LID segmentation<br/>paired dataset/]
    B --> D[/Defect LID segmentation<br/>paired dataset/]
    C --> E[Image synthesis]
    D --> E
    E --> F[/Synthetic scratch dataset/]
    F --> G[Image Modify]
    G --> H[/Final synthetic<br/>defect dataset/]
```

</example>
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
<description>若在文中提及公式，就須將其完整數學式列出。</description>
<example>
在介紹3-2-1 章節中，我們提到需要計算蒸餾損失（Distillation Loss），其公式如下：
$$ ... $$
</example>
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
<description>實驗內容必須完整對應「問題定義」。</description>
<example>
<problem-definition>
因此本研究的問題定義為：尋找一種基於輕量化（檢測速度低於30毫秒）的針織布瑕疵檢測方法，該方法能在有限資料量（少於15筆標記資料）的情況下，應用最適合的語意特性模型，並與現有方法相比可以達到相似或較佳的檢測效果。
</problem-definition>
<wrong-example>
使用不同的檢測方法在各個資料集上測試五次的平均結果如表4.5(a) 所示，我們的方法相較於另外兩個檢測方法（RFDD&FDSM）都在不同的資料集中都取得較佳的DET-curve的面積，代表我們的方法在檢測性能上具有一定程度的能力。其中每個資料集DET-curve如圖4.7~4.11所示，我們的方法取線幾乎都呈現現在靠近左下角的地方，表示方法整體的穩定度較佳。
</wrong-example>
<correct-example>
使用不同的檢測方在各個資料集上測試5次的平均結果如表4.6(a) 所示，我們的方法相較於另外兩個檢測方法（RFDD&FDSM）都在不同的資料集中都取得較佳的DET-curve的面積，代表我們的方法在檢測性能上具有一定程度的能力。其中每個資料集的DET-curve 如圖4.8~4.12所示，我們的方法曲線幾乎都呈現在靠近左下角的地方，表示方法整體的穩定度較佳。表4.7中顯示了我們的方法檢測時間，在不同資料集的測試下大約可以達到每張影像花費4ms的速度，符合在工廠需要即時檢測的需求。
</correct-example>
<explanation>
- 在問題定義中提到了檢測速度，而在後面的實驗中卻沒有檢測速度的實驗。
- 改善後新增加了檢測速度的實驗結果。
</explanation>
</example>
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
<description>對每個實驗的結果進行討論與延伸，說明實驗結果的意義與未來應用的說明。</description>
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
