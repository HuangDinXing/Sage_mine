# Benchmark System for MistakesAnalyzer

這是一個用於評估 `MistakesAnalyzer` 效能的完整 benchmark 系統。

## 目錄

- [快速開始](#快速開始)
- [資料集格式](#資料集格式)
- [使用方式](#使用方式)
- [評估指標](#評估指標)
- [輸出報告](#輸出報告)

## 快速開始

### 1. 準備資料集

建立 JSONL 格式的資料集檔案（參考 `datasets/benchmark/example.jsonl`）：

```json
{"id": "sample_001", "pdf_path": "papers/thesis_001.pdf", "expected_errors": [{"rule_name": "公式必須編號", "location": "第二章"}]}
```

### 2. 放置 PDF 檔案

將測試用的論文 PDF 檔案放在資料集指定的路徑下（例如 `datasets/benchmark/papers/`）。

### 3. 執行 Benchmark

使用 CLI 工具執行評估：

```bash
# 使用預設資料集
python -m benchmark.cli

# 或指定自訂資料集
python -m benchmark.cli --dataset datasets/benchmark/my_dataset.jsonl
```

系統預設使用 `datasets/benchmark/dataset.jsonl` 作為資料集，結果會儲存到 `datasets/benchmark/results/` 目錄。

### 4. 查看結果

評估完成後，報告會儲存在 `datasets/benchmark/results/` 目錄中。

## 資料集格式

### JSONL 格式說明

每行一個 JSON 物件，代表一個測試樣本：

```json
{
  "id": "sample_001",
  "pdf_path": "papers/thesis_001.pdf",
  "expected_errors": [
    {
      "rule_name": "公式必須編號"
    }
  ],
  "metadata": {
    "title": "範例論文",
    "author": "張三",
    "year": 2024
  }
}
```

### 欄位說明

| 欄位 | 類型 | 必填 | 說明 |
|------|------|------|------|
| `id` | string | ✓ | 樣本唯一識別碼 |
| `pdf_path` | string | ✓ | PDF 檔案相對路徑 |
| `expected_errors` | array | ✓ | 預期錯誤列表 |
| `metadata` | object | ✗ | 額外的元數據 |

### 錯誤標註格式

`expected_errors` 陣列中的每個錯誤物件：

```json
{
  "rule_name": "規則名稱"
}
```

**規則名稱** 必須與 `/app/agents/mistakes_analysis/common-mistakes.md` 中定義的規則名稱一致。

## 使用方式

### CLI 命令列工具

#### 基本用法

```bash
python -m benchmark.cli
```

系統會自動使用預設的資料集和輸出路徑：
- **資料集**: `datasets/benchmark/dataset.jsonl` (可自訂)
- **輸出目錄**: `datasets/benchmark/results/` (固定)

#### 完整參數

```bash
python -m benchmark.cli --dataset <dataset_path> --verbose
```

#### 參數說明

| 參數 | 簡寫 | 說明 |
|------|------|------|
| `--dataset` | `-d` | 資料集 JSONL 檔案路徑 (預設: `datasets/benchmark/dataset.jsonl`) |
| `--verbose` | `-v` | 啟用詳細日誌輸出 |

### 範例

#### 使用預設資料集

```bash
python -m benchmark.cli
```

#### 指定自訂資料集

```bash
python -m benchmark.cli --dataset datasets/benchmark/my_dataset.jsonl
```

#### 啟用詳細日誌

```bash
python -m benchmark.cli --verbose
```

## 評估指標

### 整體指標

- **Precision（精確率）**: 偵測出的錯誤中，有多少是真的錯誤
- **Recall（召回率）**: 所有真實錯誤中，有多少被偵測到
- **F1 Score**: Precision 和 Recall 的調和平均數
- **Hamming Loss**: 預測錯誤的標籤平均比例（越小越好）
- **Jaccard Score**: 預測與真實集合的交集比聯集

### 平均策略

- **Macro Average**: 每個規則的指標取平均（不考慮樣本數）
- **Micro Average**: 所有樣本的指標聚合後計算
- **Weighted Average**: 根據每個規則的樣本數加權平均

### 規則級別指標

每個規則會單獨計算：
- Precision, Recall, F1 Score
- True Positives (TP)
- False Positives (FP)
- False Negatives (FN)
- Support（該規則在資料集中出現的次數）

### 樣本級別指標

每個測試樣本會單獨評估其效能。

## 輸出報告

### 報告格式

Benchmark 系統會生成兩種格式的報告：

1. **JSON 格式** (`benchmark_report_YYYYMMDD_HHMMSS.json`)
   - 完整的結構化資料
   - 包含所有評估結果和指標
   - 適合程式化處理

2. **Markdown 格式** (`benchmark_report_YYYYMMDD_HHMMSS.md`)
   - 人類可讀的報告
   - 包含表格化的指標統計
   - 適合直接閱讀和分享

### 報告內容

報告包含以下部分：

1. **資料集統計**: 樣本數、規則分布等
2. **整體效能**: 總體 Precision, Recall, F1
3. **規則級別效能**: 每個規則的詳細指標
4. **樣本級別結果**: 每個樣本的評估結果
5. **失敗樣本**: 評估失敗的樣本及錯誤訊息

## 模組架構

```
benchmark/
├── __init__.py           # 模組初始化
├── dataset.py            # 資料集載入與管理
├── metrics.py            # 指標計算
├── evaluator.py          # 評估協調器
├── runner.py             # Benchmark 執行器
├── reporter.py           # 報告生成器
└── cli.py                # 命令列介面

datasets/benchmark/
├── README.md             # 資料集說明
├── example.jsonl         # 範例資料集
├── papers/               # PDF 檔案目錄
└── results/              # 輸出結果目錄

tests/benchmark/
├── __init__.py
├── test_dataset.py       # 資料集測試
├── test_metrics.py       # 指標計算測試
└── test_evaluator.py     # 評估器測試
```

## 常見問題

### Q: 如何準備測試資料集？
1. 收集要測試的論文 PDF 檔案
2. 人工標註每篇論文應該被偵測到的錯誤規則名稱
3. 將標註結果整理成 JSONL 格式
4. 確保規則名稱與系統中定義的規則一致（參考 `/app/agents/mistakes_analysis/common-mistakes.md`）
