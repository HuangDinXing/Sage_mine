# 論文常犯錯誤規則清單

<rules>

<rule>
<name>公式必須編號</name>
<scope>整篇論文</scope>
<description>在論文中出現的每一個公式，都必須進行編號，以便於引用和查找。</description>
<example>
<wrong-example>
在本文中，我們將使用以下公式來計算：
$$ E = mc^2 $$
</wrong-example>
<correct-example>
在本文中，我們將使用以下公式來計算：
$$ E = mc^2 \tag{{1}}$$
</correct-example>
</example>
</rule>

<rule>
<name>多作者引用必須標示「等人」</name>
<scope>整篇論文</scope>
<description>在引用文獻時，如果有多位作者，必須在第一作者後加上「等人」。</description>
<example>
<wrong-example>
在2021年，Ida Wahyuni提出了...
</wrong-example>
<correct-example>
在2021年，"Ida Wahyuni 等人" 提出了...
</correct-example>
</example>
</rule>

<rule>
<name>提及公式時必須列出完整公式</name>
<scope>整篇論文</scope>
<description>只要在文中提及公式，就必須將其完整數學式列出。</description>
<example>
<correct-example>
在介紹3-2-1 章節中，我們提到需要計算蒸餾損失（Distillation Loss）。然而，從細節來看，直接進行計算可能會遇到問題。這是因為舊模型和當前模型對於像素的背景機率分配並不共享相同的語意內容。
因此我們調整機率值的計算，其公式如下：
$$ ... $$
</correct-example>
</example>
</rule>

<rule>
<name>圖片尺寸必須確保內容可辨識</name>
<scope>整篇論文</scope>
<description>所有圖片的大小必須足夠清晰，確保讀者能看清楚圖片中的內容與細節。</description>
</rule>

<rule>
<name>圖片中文字必須保持清晰可讀</name>
<scope>整篇論文</scope>
<description>圖片內的字體大小必須足夠清晰，確保讀者能看清楚圖片中的文字內容。</description>
</rule>

<rule>
<name>必須要有問題定義章節</name>
<scope>緒論章節, abstract</scope>
<description>在緒論章節中，必須包含「問題定義」子章節，並明確定義研究要解決的核心問題。</description>
</rule>

<rule>
<name>背景章節必須明確說明挑戰是甚麼</name>
<scope>背景章節, Background</scope>
<description>在背景章節中，必須清楚說明當前存在的具體挑戰。</description>
<example>
<wrong-example>
在工業場域中，針織布的瑕疵檢測是一個重要的任務，可以幫助製造商確保生產的產品質量。然而，在我們的研究中由於製造商會根據訂單需求生產不同種類的針織布（圖1.1），並且每種針織布可能具有不同的樣態，這給針織布瑕疵檢測帶來了＂挑戰＂。
</wrong-example>
<correct-example>
在工程場域中，針織布的瑕疵檢測是一個重要的任務，可以幫助製造商確保生產的產品質量。然而，在我們的研究中由於製造商會根據訂單需求生產不同種類的針織布（圖 1.1），並且每種針織布可能具有不同的樣態。這使得針織布瑕疵檢測面臨著多樣性的挑戰，＂因為不同類型的針織不可能有不同的瑕疵樣態，而需要採取不同的策略＂。
</correct-example>
<explanation>
- 沒有說明清楚為什麼有不同的樣態會給瑕疵檢測帶來挑戰。
</explanation>
</example>
</rule>

<rule>
<name>相關研究中必須指出缺點或對本研究的好處</name>
<scope>相關研究章節, Related Work</scope>
<description>在相關研究章節中，介紹每一篇相關研究後，必須補充說明其缺點、限制，或對本研究的好處。</description>
<example>
<wrong-example>
此研究提出的網路架構的特別之處在於將局部二進制模式（LBP）的想法納入編碼器中，用來提取影像中的光照不便特徵，這是為了應對不同的針織布具有不同光照影響的挑戰。另外也特過輕量化網路參數以減少模型的推論時間，可以滿足工業檢測速度的要求。而本研究參考此邊文獻所提出的網路架構，將此架構應用於本研究的檢測網路。
</wrong-example>
<correct-example>
此研究提出的網路架構的特別之處在於將局部二進制模式（LBP）的想法納入編碼器中，用來提取影像中的光照不便特徵，這是為了應對不同的針織布具有不同光照影響的挑戰。另外也特過輕量化網路參數以減少模型的推論時間，可以滿足工業檢測速度的要求。＂雖然這項研究可以處理少量訓練資料與即時檢測的問題，但是缺乏對於可解釋性問題的研究。而本研究參考此篇文獻所提出的輕量網架構，以及可以利用少量資料訓練的優勢，因此將此架構應用於本研究的檢測網路＂。
</correct-example>
</example>
</rule>

<rule>
<name>研究方法章節開頭必須說明動機與章節綱要</name>
<scope>研究方法章節, Proposed Method</scope>
<description>在研究方法章節的開頭，必須先說明方法的核心動機、設計靈感與直覺 (Intuition)。</description>
<example>
<correct-example>
本研究針對提升駕駛行為安全性辨識模型的解法，是在訓練駕駛行為安全性辨識模型前多一個資料轉換的步驟，將資料轉換到有助於行為辨識的目標子空間，以此來提升駕駛行無安全性辨識模型的辨識效果。本章節第一章會先介紹Proposed method的架構圖，第二節會介紹預處理細節，第三節則是轉換方法的運作細節，第四節是訓練駕駛行為安全性辨識模型的細節。
</correct-example>
<correct-example>
本研究中所使用的資料集，為取自電子場域的電子零件，其中主要使用良品資料與刮痕資料，資料由幾個部建構成，分別為基底、金邊、銀灰色金屬蓋（以下簡稱LID），刮恆瑕疵資料瑕疵區域主要出現在LID上，良品影像中的LID顏色較均勻，且沒有顯著的黑色或白色刮痕，刮痕瑕疵影像中的LID顏色較不均勻，其中可能出現不固定位置及顏色的刮痕。
而在收集資料的過程中，我們發現在瑕疵資料集中，刮痕瑕疵的像素總占比占LID部分大約3-5%左右，其餘部分的LID特徵良品與瑕疵部分差異不是很大，因此我們提出的生成方法單除針對刮痕瑕疵的部分進行生成，其餘部分使用真實影像進行合成，讓生成系統在合成影像過程中有較小的負擔。
</correct-example>
<explanation>
- 解決方案章節的一開始就必須描述好動機等。
- 並描述這章節的大綱。
</explanation>
</example>
</rule>

<rule>
<name>研究方法中每一模組必須說明設計原因</name>
<scope>研究方法章節, Proposed Method</scope>
<description>在研究方法章節中，描述方法中的每一個步驟或模組時，都必須解釋其設計原因與預期達成的目的，避免只描述流程，而不解釋「為什麼這麼設計」。</description>
<example>
<wrong-example>
- 3.3 特性分類模組
透過第3.2章節介紹的特性模型訓練模組所訓練出具有語意特性的模型後，為了從這些特性模型當中選擇一個合適的模型來進行知識遷移到目標領域（Target domain），藉由遷移學習的方式可以減少在目標領域/資料上面中的資料樣本數量要求。然而由於本研究的方法會先產生數個預訓練模型（pre-train model），故需要從數個預線練模型中選擇一個與目標資料特性相似的模型，因此本章節介紹之模組其目的為會更具資料的特性自動選擇合適的預訓練模型以進行遷移學習。
此模型的流程如圖3.6所示。首先會將目前的影像藉由Multi-task model取得重建後的影像與此布種的Multi-label語意特性向量，如圖3.6a所示，取得這些資料的相關資訊後，接著根據這些資訊開始進行。
</wrong-example>
<correct-example>
- 3.3 特性分類模組
由於製造商會隨著訂單需求生產不同的針織布，生產的產品中可以會有新的特性針織布或者是曾經見過的。故本研究為了處理可能會有新特性的針織布的情況發生，因此設計此特性分類模組用於分類目前要檢測針織布是否為未知或已知的特性。若是已知的類別即可以利用先前學習的檢測模型進行知識遷移，而未知的類別即需要存放至資料庫，以便後續生產該特性的針織布時可以使用。
透過第3.2章節介紹的特性模型訓練模組所訓練出具有語意特性的模型後，為了從這些特性模型當中選擇一個合適的模型來進行知識遷移到目標領域（Target domain），藉由遷移學習的方式可以減少在目標領域/資料上面的資料樣本數量要求。然而由於本研究的方法會先產生數個預訓練模型（pre-train model），故需要從數個預訓練模型中選擇一個與目標資料特性相似的模型，因此本章節介紹之模組其目的為會根據資料的特性自動選擇合適的預訓練模型已進行遷移學習。
</correct-example>
<explanation>
- 如果沒有原因無法得知此module為什麼必須存在。
</explanation>
</example>
</rule>

<rule>
<name>不得保留嘗試過卻未採用的方法</name>
<scope>研究方法章節, Proposed Method</scope>
<description>在研究方法章節中，只保留最終採用且與結論直接相關的方法，省略所有在研究過程中嘗試過但最終未被採用的方法。</description>
<example>
<wrong-example>
- 3.2 影像分析模型
- 3.2.1 VGG16-UNet 分類器
- 3.2.2 VGG16-UNet-GAP 分類器
- 3.2.3 VGG16-UNet-NetVLAD 分類器
- 3.2.4 VGG16-GAP 分類器
- 3.2.5 VGG16-UNet-CBAM-GAP 分類器
- 3.2.6 VGG16-CBAM-GAP 分類器
</wrong-example>
<correct-example>
- 3.2 影像分類模型
- 3.2.1 VGG16-UNet-GAP 分類器
- 3.2.2 VGG16-UNet-NetVLAD 分類器
</correct-example>
<explanation>
- 研究過程中所嘗試的模型不必寫出來，只要保留最重要的模型(與結論相關)即可。
</explanation>
</example>
</rule>

<rule>
<name>實驗章節開頭必須說明各實驗目的與差異</name>
<scope>實驗章節, Experiments</scope>
<description>在實驗章節的開頭，必須總覽所有實驗，並說明每一個實驗的具體目的與設計上的差異。</description>
<example>
<correct-example>
本章節總共分為六個小節，第一小節介紹我們實驗使用的評估指標以及模型細節，第二小節為本次實驗使用的語意分割模型架構，第三小節為本次實驗使用的資料集介紹，第四小節為深色刮痕擴增實驗，第五小節為完整生成與部分生成實驗，第六小節為淺色刮痕生成替代實驗。
</correct-example>
</example>
</rule>

<rule>
<name>實驗內容必須對應問題定義</name>
<scope>實驗章節, Experiments, 問題定義</scope>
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
<name>必須說明資料集構成</name>
<scope>實驗章節, Experiments</scope>
<description>必須詳細說明所使用資料集的特性，例如訓練/測試資料量等。</description>
</rule>

<rule>
<name>與他人結果比較時必須標示硬體環境</name>
<scope>實驗章節, Experiments</scope>
<description>如果是拿別人做的實驗結果來比較，必須明確列出本研究使用的硬體設備資訊（CPU、GPU 型號等），以確保比較公平性。如果是重現別人的實驗結果來比較則不用。</description>
<example>
<wrong-example>
在表4.7中顯示了我們的方法檢測時間，在不同資料集的測試下大約可以達到每張影像花費4ms的速度，符合在工廠需要即時檢測的需求。
</wrong-example>
<correct-example>
在表4.7中顯示了我們的方法檢測時間，在不同資料集的測試下大約可以達到每張影像花費4ms的速度，符合在工廠需要即時檢測的需求。表4.8為實驗硬體列表。
表4-8：實驗硬體列表
| 硬體 | 型號                    |
| ---- | ----------------------- |
| CPU  | Intel i7-8700           |
| GPU  | NVIDIA GeForce RTX 2080 |
</correct-example>
</example>
</rule>

<rule>
<name>案例討論必須條列方法優缺點</name>
<scope>案例討論章節</scope>
<description>針對成功或失敗的案例進行討論時，需明確條列出本研究方法的優點與缺點/限制。</description>
<example>
<correct-example>
- 最後，我們根據實驗結果整理了從手動端到測試端轉變成多等級自動化測試的優點與缺點，首先是優點的部分如下：
    - 更快找出管道中的錯誤：從實驗中可以看到減少了平均TTN，在每次進行偵測時，不再需要執行整個管道，而是可以針對受測試的目標執行就好，尤其機器學習的每個模組都需要處理大量的資料，每次少執行部分管道都可以減少測試時執行管道的時間。
    - 管道元件可以獨立進行偵錯：從實驗中可以看到一次性回報了單一管道中的多個錯誤，不需要擔心後面元件的錯誤是因為前面元件的錯誤而誤判。
    - 提升管道品質：相較於原本更具模型效能來評估管道是否正確的方式，應用不同等級的測試案例可以針對管道中的產物去檢查，找出隱含在管道中影響模型效能不顯著的錯誤。
- 以下是缺點的部分：
    - 開發人員須事先設計更多測試案例：過往是更具模型效果好壞來評估管道是否正確運作，所以測試資料只要提供投入管道前的資料即可，引進多等級的測試後，開發人員需要更具不同等級撰寫更多測試案例，並準備每個案例所需要資料，這些資料甚至包含管道中產生的一些特徵，需要提前做出更多的準備。
</correct-example>
<explanation>
- 以條列式方式列出提出方法的優缺點
</explanation>
</example>
</rule>

<rule>
<name>結論與展望必須交代方法限制與副作用</name>
<scope>結論與未來展望章節, Conclusion and Future Work</scope>
<description>在結論與未來展望章節中，除了總結貢獻外，必須補充說明本研究方法需要注意的限制與可能的副作用。</description>
</rule>

<rule>
<name>複雜流程說明必須提供圖表輔助</name>
<scope>研究方法章節, Proposed Method</scope>
<description>優先使用圖表、流程圖來輔助解釋複雜的概念與流程，會比純文字更容易理解。</description>
<example>
<correct-example>
本章節根據資料及特性制定三組實驗進行驗證，因為刮痕顏色資料集數量的不平衡，我們分別分類為深色刮痕資料以及淺色刮痕資料進行實驗。而我們的生成方法主要合成的刮痕樣態為深色刮痕，其中使用的生成器架構為 Pix2PixHD 網路進行生成，因此我們另外設計實驗以驗證使用 Pix2PixHD 進行完整生成以及使用 SGS 分割生成的效果之間的差異。

``` mermaid
graph TD
    A[/Scratch defect dataset/] --> B[/Dark Scratch dataset/]
    A --> C[/Light Scratch dataset/]
    B --> D[Pix2PixHD generate method]
    B --> E[SGS generate method]
```
</correct-example>
<explanation>
- 比起只使用文字說明資料集特性，提供圖片搭配文字更能讓讀者了解脈絡。
</explanation>
</example>
</rule>

<rule>
<name>研究方法必須完整</name>
<scope>研究方法章節, Proposed Method</scope>
<description>在研究方法章節中，流程圖或架構圖必須確保讀者能依此流程解決問題。不能只用章節描述，而不畫在流程圖裡。</description>
</rule>

<rule>
<name>研究方法章節結構必須逐一對應流程圖步驟</name>
<scope>研究方法章節, Proposed Method</scope>
<description>在研究方法章節中，描述方法中的每一個步驟或模組時，都必須對應到流程圖中的每一個步驟，確保讀者能依此流程解決問題。</description>
<example>
<architecture-diagram>
``` mermaid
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
</architecture-diagram>
<wrong-example>
- 3-1 資料集
- 3-2 資料前處理
- 3-3 影像指引生成器
- 3-4 影像組合器
</wrong-example>
<correct-example>
- 3-1 資料前處理
- 3-2 合成影像組成
    - 3-2.1 影像指引生成器
    - 3-2.2 基本單元影像生成器
- 3-3 合成影像修正
</correct-example>
<explanation>
- 其中Proposed method提供了許多步驟，但論文中的目錄卻和Proposed method對應不起來。
- 文章架構應該要參照Proposed method中的架構來撰寫。
- 也就是在接下來每一小節中寫出流程圖中的每一步驟的細節。
- 以這個例子來說，既然proposed method中提供了許多步驟，那麼第3章中也必須有足夠多的小節來一一對應、一一說明。
</explanation>
</example>
</rule>

<rule>
<name>研究方法的結果必須跟問題定義的目標一致</name>
<scope>研究方法章節, Proposed Method, 問題定義</scope>
<description>在研究方法章節中，流程圖或架構圖必須對應到「問題定義」中所提到的問題，確保讀者能依此流程解決問題。</description>
<example>
<problem-definition>
本研究問題定義：
在辨識安全與不安全駕駛行為的問題上，找出能利用虛擬環境資料取代真實環境資料訓練駕駛行為安全性辨識模型以辨識真實環境駕駛行為安全性的方法。
</problem-definition>
<wrong-example>
``` mermaid
graph TD
    A(開始) --> B[/虛擬環境原始資料/真實環境原始資料/]
    B --> C[預處理]
    C --> D[主成分分析/線性判別分析]
    D --> E[/降維後的訊號/]
    E --> F[訓練SVM分類器]
    F --> G[/SVM分類器/]

    subgraph 測試資料處理
        J[/真實環境原始資料/] --> K[預處理]
        K --> L[主成分分析/線性判別分析]
    end

    G --> H[用SVM分類器預測安全與不安全行為]
    L --> H
    H --> I[/預測結果/]
```
</wrong-example>
<correct-example>
``` mermaid
graph TD
    A(開始) --> B[/虛擬環境原始資料/]
    B --> C["第一步: 預處理(centering / non-centering)"]
    C --> D["第二步: 主成分分析 / 線性判別分析"]
    D --> E["第三步: 訓練SVM分類器"]
    E --> F["駕駛行為安全性辨識模型[S-PCA-R模型/C-S-PCA-R模型/S-LDA-R模型/C-S-LDA-R模型]"]
    F --> G(結束)
```
</correct-example>
<explanation>
- 在問題定義中，提出解決方案能拿到一個「模型」，但proposed method中的流程圖最後是得到的是「預測結果」。
- 出現矛盾。
- 且紅框中使用虛擬和真實兩種資料，但問題定義只使用虛擬資料
- 如果問題定義說這篇論文能產出一個模型，那其他人根據你的Proposed Method就能產生一個模型。
</explanation>
</example>
</rule>

<rule>
<name>研究方法不得混入實驗設計</name>
<scope>研究方法章節, Proposed Method, 問題定義</scope>
<description>在研究方法章節中，流程圖或架構圖避免將實驗設計的部分納入其中。</description>
<example>
<problem-definition>
本研究問題定義：
在辨識安全與不安全駕駛行為的問題上，找出能利用虛擬環境資料取代真實環境資料訓練駕駛行為安全性辨識模型以辨識真實環境駕駛行為安全性的方法。
</problem-definition>
<wrong-example>
``` mermaid
graph TD
    A(開始) --> B[/虛擬環境原始資料/真實環境原始資料/]
    B --> C[預處理]
    C --> D[主成分分析/線性判別分析]
    D --> E[/降維後的訊號/]
    E --> F[訓練SVM分類器]
    F --> G[/SVM分類器/]

    subgraph 測試資料處理
        J[/真實環境原始資料/] --> K[預處理]
        K --> L[主成分分析/線性判別分析]
    end

    G --> H[用SVM分類器預測安全與不安全行為]
    L --> H
    H --> I[/預測結果/]
```
</wrong-example>
<correct-example>
``` mermaid
graph TD
    A(開始) --> B[/虛擬環境原始資料/]
    B --> C["第一步: 預處理(centering / non-centering)"]
    C --> D["第二步: 主成分分析 / 線性判別分析"]
    D --> E["第三步: 訓練SVM分類器"]
    E --> F["駕駛行為安全性辨識模型[S-PCA-R模型/C-S-PCA-R模型/S-LDA-R模型/C-S-LDA-R模型]"]
    F --> G(結束)
```
</correct-example>
<explanation>
- 得到SVM分類器到這邊就應該就結束了，至於預測安全不安全就是屬於實驗設計的範圍。
- 研究方法是拿到問題定義的結果，而實驗設計則是負責測試、驗證我結果的好壞。
</explanation>
</example>
</rule>

</rules>