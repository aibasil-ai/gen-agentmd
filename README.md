# AGENTS.md 生成器

這是一個簡易工具，可透過 **OpenAI Responses API** 或 **Gemini API** 以短提示產生 `AGENTS.md`，提供 CLI 與 Web UI 兩種使用方式。

## 功能特色
- 支援 OpenAI / Gemini 兩種供應商
- 可輸入短提示快速產生專案導引文件 `AGENTS.md`
- Web UI 支援預覽、複製、下載與寫入檔案
- CLI 可用於腳本與自動化流程

## 專案結構
- `agents_generator.py`：共用產生邏輯（OpenAI/Gemini 呼叫與輸出整理）
- `generate_agents.py`：CLI 入口
- `web_server.py`：Web UI 伺服器（含 `/api/generate`）
- `web/`：前端靜態資源（HTML/CSS/JS）
- `requirements.txt`：Python 相依套件

## 提示詞組合方式
- OpenAI：使用 `instructions`（系統指示）+ `input`（使用者提示）分開傳遞
- Gemini：使用 `GenerateContentConfig(system_instruction=...)` 作為系統指示，`contents` 僅放使用者提示

## 範例請求

### Web API（`/api/generate`）
```bash
curl -s http://127.0.0.1:8787/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "openai",
    "model": "gpt-4o",
    "api_key": "sk-REDACTED",
    "prompt": "Python CLI 工具，pytest/black/mypy，規範簡潔",
    "output": "AGENTS.md",
    "write_file": true,
    "force": false
  }'
```

```bash
curl -s http://127.0.0.1:8787/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "api_key": "AIza...REDACTED",
    "prompt": "Node.js 服務，eslint/prettier，部署在 Kubernetes",
    "output": "AGENTS.md",
    "write_file": false
  }'
```

### 回應範例
成功回應：
```json
{
  "ok": true,
  "content": "# AGENTS.md\n\n...",
  "wrote_file": true,
  "path": "/path/to/AGENTS.md"
}
```

成功回應欄位說明：
- `ok`：是否成功
- `content`：產生的 AGENTS.md 內容
- `wrote_file`：是否已寫入檔案
- `path`：寫入的檔案路徑（若未寫入則為 `null`）

錯誤回應：
```json
{
  "ok": false,
  "error": "請輸入提示內容。"
}
```

### 錯誤狀態碼
- `400`：請求內容不完整或 JSON 格式錯誤（例如未提供 `prompt`）
- `404`：路由不存在（例如打到 `/api/unknown`）
- `409`：檔案已存在且未勾選覆寫（`write_file=true` 且 `force=false`）
- `500`：伺服器內部錯誤（例如缺少套件或 API key）

### 常見錯誤碼對應處理動作
- `400`：檢查 JSON 格式與欄位（特別是 `prompt`），前端可重新送出
- `404`：確認請求路徑為 `/api/generate`
- `409`：勾選覆寫或改輸出檔名
- `500`：檢查是否有安裝套件、API key 是否正確、伺服器 log (`/tmp/agents_web.log`)

### 前端會收到的錯誤訊息範例
- `請輸入提示內容。`
- `JSON 格式錯誤。`
- `檔案已存在，請勾選覆寫或更換檔名。`
- `未提供 API 金鑰，請在介面輸入或設定 OPENAI_API_KEY。`
- `未提供 API 金鑰，請在介面輸入或設定 GEMINI_API_KEY。`
- `缺少 openai 套件，請先安裝 requirements.txt。`
- `缺少 google-genai 套件，請先安裝 requirements.txt。`
- `不支援的供應商，請選擇 OpenAI 或 Gemini。`

### 常見失敗排查
- 確認 `.venv` 內已安裝相依套件：`pip install -r requirements.txt`
- 確認 API key 已設定環境變數或在 UI 輸入（OpenAI 用 `OPENAI_API_KEY`、Gemini 用 `GEMINI_API_KEY`）
- 若要寫檔，確認 `write_file=true`，且檔案不存在或已勾選覆寫
- 伺服器端有例外時，可查看 `/tmp/agents_web.log`

### Debug 範例請求
使用 `curl -v` 觀察 HTTP 狀態碼與回應內容：
```bash
curl -v http://127.0.0.1:8787/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "openai",
    "prompt": "Python CLI 工具，pytest/black/mypy，規範簡潔",
    "write_file": false
  }'
```

檢查 JSON 回應是否包含 `ok`、`error`：
```bash
curl -s http://127.0.0.1:8787/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "gemini",
    "prompt": "Node.js 服務，eslint/prettier，部署在 Kubernetes",
    "write_file": false
  }' | jq .
```

### UI 操作流程（文字步驟）
1. 啟動伺服器：`.venv/bin/python web_server.py`
2. 開啟瀏覽器進入 `http://127.0.0.1:8787`
3. 在「供應商」選擇 OpenAI 或 Gemini
4. 視需要填入「模型」與「API 金鑰」（留空則使用環境變數）
5. 輸入「專案描述」提示文字
6. 若要寫入檔案，勾選「寫入專案目錄」，需要覆寫則再勾選「若已存在則覆寫」
7. 點擊「產生 AGENTS.md」，等待結果出現在右側預覽
8. 可使用「複製」或「下載」按鈕取得內容

### CLI 操作流程
1. 確認已進入虛擬環境並安裝相依套件
2. 設定 OpenAI 或 Gemini 的 API key（或在指令列用 `--api-key` 覆寫）
3. 執行指令：
   - OpenAI：
     ` .venv/bin/python generate_agents.py --provider openai -p "你的提示" `
   - Gemini：
     ` .venv/bin/python generate_agents.py --provider gemini -p "你的提示" `
4. 若要改輸出檔名，加入 `-o MyAgents.md`
5. 若要避免覆寫，保持預設；需要覆寫加上 `--force`

### 環境變數檢查步驟
1. 檢查是否已設定：
   - `echo $OPENAI_API_KEY`
   - `echo $GEMINI_API_KEY`
2. 如需臨時設定：
   - `export OPENAI_API_KEY="your_openai_key"`
   - `export GEMINI_API_KEY="your_gemini_key"`
3. 可選模型變數：
   - `export OPENAI_MODEL="gpt-4o"`
   - `export GEMINI_MODEL="gemini-2.5-flash"`

## 故障排除 FAQ

**Q1：畫面顯示「未提供 API 金鑰」？**  
A：請確認已設定環境變數（`OPENAI_API_KEY` 或 `GEMINI_API_KEY`），或在 UI/CLI 直接輸入 `--api-key`。  

**Q2：回應顯示「缺少 openai / google-genai 套件」？**  
A：請在虛擬環境內執行 `pip install -r requirements.txt`。  

**Q3：寫入檔案失敗或顯示「檔案已存在」？**  
A：勾選 UI 的「若已存在則覆寫」或 CLI 加上 `--force`。  

**Q4：API 呼叫成功但內容是空的？**  
A：模型可能回傳空輸出，請改換提示或模型再試一次。  

**Q5：瀏覽器打不開 UI？**  
A：確認 `web_server.py` 是否啟動，並使用 `http://127.0.0.1:8787`。若改過 port，請用對應位址。  

**Q6：如果想在區網或對外提供服務？**  
A：請設定 `--host 0.0.0.0` 並加上 HTTPS 或反向代理與存取控制，避免 API key 明文傳輸。  

### CLI
```bash
.venv/bin/python generate_agents.py \
  --provider openai \
  --model gpt-4o \
  --api-key sk-REDACTED \
  -p "Python CLI 工具，pytest/black/mypy，規範簡潔"
```

```bash
.venv/bin/python generate_agents.py \
  --provider gemini \
  --model gemini-2.5-flash \
  --api-key AIza...REDACTED \
  -p "Node.js 服務，eslint/prettier，部署在 Kubernetes"
```

## 需求
- Python 3.10+
- 供應商 API 金鑰（擇一或兩者皆可）
  - OpenAI：`OPENAI_API_KEY`
  - Gemini：`GEMINI_API_KEY`

## 最新模型選擇建議（以官方 Models 頁為準）
- OpenAI
  - `gpt-5.2`：最新旗艦通用模型，適合高品質產出
  - `gpt-5.2-pro`：更重視精準度與深度推理（速度較慢）
  - `gpt-5-mini`：成本/速度更友善，適合一般生成
  - `gpt-5-nano`：極低成本、適合大量或草稿輸出
  - （可選）`o3-pro`：偏重高難度推理任務（速度較慢）
- Gemini
  - `gemini-3-pro-preview`：Gemini 3 系列預覽版，高能力取向
  - `gemini-3-flash-preview`：偏平衡速度與規模的預覽版
  - `gemini-2.5-pro`：穩定版高能力模型
  - `gemini-2.5-flash-lite`：穩定版輕量模型

> 提醒：Preview/Latest 型號可能隨版本更新而變動，若要穩定上線建議使用 Stable 型號或固定版本字串。

## 安裝（建議使用虛擬環境）
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## 環境變數
```bash
# OpenAI
export OPENAI_API_KEY="your_openai_key"
export OPENAI_MODEL="gpt-4o"        # 可選

# Gemini
export GEMINI_API_KEY="your_gemini_key"
export GEMINI_MODEL="gemini-2.5-flash"  # 可選
```

## CLI 使用方式
```bash
.venv/bin/python generate_agents.py \
  --provider openai \
  --api-key YOUR_OPENAI_KEY \
  -p "Python CLI 工具，pytest/black/mypy，規範簡潔"
```

```bash
.venv/bin/python generate_agents.py \
  --provider gemini \
  --api-key YOUR_GEMINI_KEY \
  -p "Node.js 服務，eslint/prettier，部署在 Kubernetes"
```

常用參數：
- `--provider`：`openai` / `gemini`
- `--model`：指定模型（不指定則使用預設）
- `--api-key`：覆寫環境變數
- `--stdout`：只輸出到終端
- `--force`：覆寫既有檔案

## Web UI 使用方式
```bash
.venv/bin/python web_server.py --host 127.0.0.1 --port 8787
```
打開瀏覽器：
```
http://127.0.0.1:8787
```

操作重點：
- 供應商選擇 OpenAI / Gemini
- 可在 UI 輸入 API key（僅用於本次請求，不會儲存）
- 勾選「寫入專案目錄」可直接產生檔案

## 安全性注意
- Web UI 透過 HTTP 傳送 API key，建議僅在本機使用。
- 若需對外提供服務，請搭配 HTTPS 或反向代理並加上存取控制。

## 授權
本專案採用 MIT License。

## 驗證
```bash
.venv/bin/python -m py_compile agents_generator.py generate_agents.py web_server.py
```
