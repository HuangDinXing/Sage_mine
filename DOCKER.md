# Docker 部署指南

## 快速開始

### 前置需求
- Docker Desktop（Windows/Mac）或 Docker Engine（Linux）
- Docker Compose v2+
- NVIDIA GPU + NVIDIA Container Toolkit（用於 GPU 加速）

### 初次設定

1. **複製環境變數檔案**
   ```bash
   cp .env.example .env
   ```

2. **編輯 `.env` 檔案，填寫必要資訊**
   - `JWT_SECRET_KEY`: 用於 JWT 認證的密鑰
   - `API_KEY`: Google Gemini API 金鑰
   - `LANGSMITH_API_KEY`: LangSmith API 金鑰（可選）
   - 其他資料庫密碼等

3. **啟動服務**

   **Windows (PowerShell):**
   ```powershell
   .\docker.ps1 dev
   ```

   **Linux/Mac:**
   ```bash
   make dev
   # 或
   docker compose -f compose.dev.yaml up --build
   ```

## 啟動方式

### 開發環境

**特點：**
- 支援 hot-reload（程式碼變更即時生效）
- 掛載本地程式碼目錄
- 包含除錯工具
- 前台運行，可看到即時 logs

**Windows:**
```powershell
.\docker.ps1 dev        # 前台運行
.\docker.ps1 up-dev     # 背景運行
```

**Linux/Mac:**
```bash
make dev                # 前台運行
make up-dev             # 背景運行
```

### 生產環境

**特點：**
- 優化的映像大小
- 多階段建置
- 健康檢查
- 非 root 用戶運行
- 背景運行

**Windows:**
```powershell
.\docker.ps1 prod
```

**Linux/Mac:**
```bash
make prod
```

## 常用指令

### Windows (PowerShell)

```powershell
# 啟動開發環境
.\docker.ps1 dev

# 啟動生產環境
.\docker.ps1 prod

# 建置映像檔
.\docker.ps1 build-dev
.\docker.ps1 build-prod

# 停止所有容器
.\docker.ps1 down

# 查看 logs
.\docker.ps1 logs

# 清理所有容器、映像、volumes
.\docker.ps1 clean

# 檢查 GPU 狀態
.\docker.ps1 gpu-check
```

### Linux/Mac (Makefile)

```bash
# 啟動開發環境
make dev

# 啟動生產環境
make prod

# 建置映像檔
make build-dev
make build-prod

# 停止所有容器
make down

# 查看 logs
make logs

# 清理所有容器、映像、volumes
make clean

# 檢查 GPU 狀態
make gpu-check
```

### 原始 Docker Compose 指令

```bash
# 開發環境
docker compose -f compose.dev.yaml up --build
docker compose -f compose.dev.yaml down

# 生產環境
docker compose -f compose.prod.yaml up -d --build
docker compose -f compose.prod.yaml down

# 查看特定服務的 logs
docker compose -f compose.dev.yaml logs -f sage-backend
docker compose -f compose.dev.yaml logs -f sage-frontend

# 進入容器內部
docker compose -f compose.dev.yaml exec sage-backend bash
docker compose -f compose.dev.yaml exec sage-frontend sh
```

## 架構說明

### 服務組成

1. **sage-frontend** (Next.js frontend)
   - Port: 3000
   - 開發模式：hot-reload 支援
   - 生產模式：standalone output

2. **sage-backend** (FastAPI)
   - Port: 8000
   - GPU/CUDA 支援（Docling 文件處理）
   - 包含 Pandoc、TeXLive 等文件工具

3. **chroma** (Vector Database)
   - Port: 8001
   - 用於向量儲存

4. **postgres** (PostgreSQL 16)
   - Port: 5432
   - 持久化資料儲存

### Docker 映像優化

#### Backend
- **Dev**: 基於 Ubuntu 22.04 + CUDA 13.0
  - 完整開發工具
  - Volume mount 支援 hot-reload

- **Prod**: 多階段建置
  - Stage 1: 基礎依賴（系統工具、Python、文件處理工具）
  - Stage 2: Python 套件安裝（使用 BuildKit cache）
  - Stage 3: 最終映像（CUDA runtime + 應用程式）
  - 非 root 用戶運行

#### Frontend (sage-frontend)
- **Dev**: 基於 Node 23 Alpine
  - pnpm cache mount
  - Volume mount 支援 hot-reload

- **Prod**: 多階段建置
  - Deps stage: 安裝依賴
  - Builder stage: 建置應用程式
  - Runner stage: Next.js standalone server

## 效能優化

### 建置速度優化

1. **BuildKit Cache Mount**
   - pip cache: `/root/.cache/pip`
   - pnpm cache: `/root/.pnpm-store`

2. **多階段建置**
   - 分離依賴安裝與應用程式建置
   - 共用基礎層快取

3. **.dockerignore**
   - 排除不必要的檔案
   - 減少 build context 大小

### GPU 使用

確保已安裝 NVIDIA Container Toolkit:

```bash
# 檢查 GPU 可用性
docker run --rm --gpus all nvidia/cuda:13.0.0-base-ubuntu22.04 nvidia-smi

# 在運行中的容器檢查
docker compose -f compose.dev.yaml exec backend check-gpu
```

## 疑難排解

### 常見問題

**1. 容器無法啟動**
```bash
# 查看 logs
docker compose -f compose.dev.yaml logs

# 重新建置
docker compose -f compose.dev.yaml up --build --force-recreate
```

**2. GPU 無法使用**
```bash
# 確認 NVIDIA Container Toolkit 已安裝
nvidia-container-cli info

# 測試 GPU
docker compose -f compose.dev.yaml exec backend python3 -c "import torch; print(torch.cuda.is_available())"
```

**3. Port 衝突**
```bash
# 修改 compose.yaml 中的 port mapping
# 例如：將 3000:3000 改為 3001:3000
```

**4. 磁碟空間不足**
```bash
# 清理未使用的映像
docker system prune -a

# 或使用腳本完全清理
.\docker.ps1 clean  # Windows
make clean          # Linux/Mac
```

**5. 建置很慢**
```bash
# 確保啟用 BuildKit
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

# 或在 .env 檔案中設定
```

## 進階使用

### 自訂建置參數

```bash
# 指定 PyTorch 版本
docker compose -f compose.prod.yaml build --build-arg TORCH_VERSION=2.9.0

# 指定 CUDA 版本
docker compose -f compose.prod.yaml build --build-arg TORCH_CUDA=cu118
```

### 僅啟動特定服務

```bash
# 只啟動 backend 和 postgres
docker compose -f compose.dev.yaml up backend postgres
```

### 擴展服務

```bash
# 啟動多個 backend instances
docker compose -f compose.prod.yaml up --scale backend=3
```

## 維護

### 更新依賴

**Backend:**
```bash
# 更新 requirements.txt 後重新建置
docker compose -f compose.dev.yaml build --no-cache sage-backend
```

**Frontend:**
```bash
# 更新 package.json 後重新建置
docker compose -f compose.dev.yaml build --no-cache sage-frontend
```

### 資料備份

```bash
# 備份 PostgreSQL
docker compose -f compose.prod.yaml exec postgres pg_dump -U user sage_db > backup.sql

# 備份 Chroma 資料
docker cp $(docker compose -f compose.prod.yaml ps -q chroma):/chroma/chroma ./chroma-backup
```

## 監控與日誌

### 查看日誌

```bash
# 即時查看所有服務 logs
docker compose -f compose.prod.yaml logs -f

# 查看特定服務
docker compose -f compose.prod.yaml logs -f backend

# 查看最近 100 行日誌
docker compose -f compose.prod.yaml logs --tail=100 backend

# 查看特定時間範圍的日誌
docker compose -f compose.prod.yaml logs --since 2024-01-01T00:00:00

# 檢查資源使用
docker stats

# 查看服務健康狀態
docker compose -f compose.prod.yaml ps
```

### 日誌輪替配置

所有服務已配置自動日誌輪替，避免日誌文件無限增長：

**開發環境（compose.dev.yaml）：**
- sage-frontend & sage-backend: 最大 50MB，保留 5 個檔案
- postgres & chroma: 最大 20MB，保留 3 個檔案

**生產環境（compose.prod.yaml）：**
- sage-frontend & sage-backend: 最大 10MB，保留 3 個檔案
- postgres & chroma: 最大 10MB，保留 2 個檔案

所有日誌都會自動壓縮以節省空間。

### 查看日誌檔案位置

```bash
# 查看容器的日誌檔案路徑
docker inspect --format='{{.LogPath}}' <container_id>

# 直接查看日誌檔案
sudo tail -f $(docker inspect --format='{{.LogPath}}' <container_id>)
```

### 清理舊日誌

```bash
# Docker 會自動處理日誌輪替，但如果需要手動清理：
docker compose -f compose.prod.yaml down
sudo truncate -s 0 $(docker inspect --format='{{.LogPath}}' <container_id>)
```
