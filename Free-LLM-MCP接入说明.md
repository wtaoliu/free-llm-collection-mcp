# Free-LLM-Collection MCP 接入说明

把 [Free-LLM-Collection](https://github.com/for-the-zero/Free-LLM-Collection)（免费大模型 API 合集）
做成一个 **MCP 服务**，同时支持两种用法：

1. **本地「专家智能体」APP**：以 `streamable-http` 在 `127.0.0.1:8765/mcp` 监听，`server.js` 代理通过 `mcp.json` 接入。
2. **通用 MCP 客户端 / ModelScope 托管部署**：以 `stdio` 命令行方式启动，通过 `uvx` 或 `python` 运行。

> 默认传输为 `stdio`（方便命令行和托管部署）；本地 APP 启动脚本 `start_free_llm_mcp.bat` 已自动设置 `FREE_LLM_MCP_TRANSPORT=streamable-http`。

---

## 一、本目录新增的文件

| 文件 | 作用 |
|---|---|
| `free_llm_mcp_server.py` | MCP 服务主程序（FastMCP，同时支持 stdio / streamable-http） |
| `free_llm_collection.py` | 数据层：拉取 / 缓存 / 解析 `Taple.json`（不依赖 mcp） |
| `free_llm_mcp_requirements.txt` | 依赖：`mcp>=1.3.0` |
| `start_free_llm_mcp.bat` | 本地 APP 一键启动脚本（streamable-http 模式） |
| `pyproject.toml` | Python 打包配置，用于 `pip install` 或 `uvx` 运行 / ModelScope 托管部署 |
| `Taple.cache.json` | 首次运行后自动生成的数据缓存（可删，会自动重建） |

`mcp.json` 中已内置条目 **「Free-LLM合集」**：
```json
"Free-LLM合集": {
  "url": "http://127.0.0.1:8765/mcp",
  "transport": "streamable-http",
  "disabled": false,
  "headers": {},
  "remark": "本地 Free-LLM-Collection 免费大模型合集：列出/搜索全部免费 provider 与模型，并可直连 OpenAI 兼容 endpoint 发起对话（需配置对应 API key 环境变量）。",
  "domains": ["AI", "模型", "免费"],
  "paramAuth": {},
  "allowCrossHost": false,
  "allowedHosts": []
}
```

---

## 二、方式一：接入本地「专家智能体」APP

### 1. 启动本 MCP 服务（必须，且保持运行）
双击 `start_free_llm_mcp.bat`（或命令行在本目录执行它）。它会：
- 自动检测 `python`；
- `pip install -r free_llm_mcp_requirements.txt`；
- 设置 `FREE_LLM_MCP_TRANSPORT=streamable-http`；
- 启动服务，监听 `http://127.0.0.1:8765/mcp`。

> ⚠️ 这个窗口要**一直开着**（服务进程）。关掉窗口 = 停止服务。
> APP 调它时必须这个服务在跑，否则会连接失败。

### 2. 启动 APP（如尚未启动）
双击 APP 的 `start-app.bat`（或你原来的启动方式），打开 `http://127.0.0.1:8000/app.html`。

### 3. 硬刷新
浏览器里 **Ctrl+Shift+R** 硬刷新，让前端重新拉 `/api/mcp-config`，加载到「Free-LLM合集」。

---

## 三、方式二：通用 MCP 客户端（stdio 模式）

适用于 Claude Desktop、Cursor、VS Code、Cherry Studio 等客户端，配置示例：

```json
{
  "mcpServers": {
    "free-llm-collection": {
      "command": "uvx",
      "args": ["free-llm-collection-mcp"],
      "env": {
        "OPENROUTER_API_KEY": "<在此填入你的OpenRouter密钥>",
        "GEMINI_API_KEY": "xxxx"
      }
    }
  }
}
```

或用 Python 直接运行（不安装）：
```bash
python free_llm_mcp_server.py
```

由于默认就是 `stdio`，无需额外设置环境变量。

---

## 四、方式三：部署到 ModelScope MCP 广场（可托管部署）

ModelScope 支持「自定义 MCP」并通过 `uvx` 命令运行。本 MCP 已做打包准备，可以部署。

### 4.1 满足托管部署的条件

| 条件 | 本 MCP 状态 |
|---|---|
| 有 `pyproject.toml` | ✅ 已提供 |
| 有命令行入口脚本 | ✅ `free-llm-collection-mcp = free_llm_mcp_server:main` |
| 默认 stdio 传输 | ✅ 默认 `stdio` |
| 依赖可自动安装 | ✅ 仅 `mcp>=1.3.0` |
| 只读文件系统不崩溃 | ✅ 缓存写失败会被吞掉，可设 `FREE_LLM_CACHE_DIR` |

### 4.2 部署到 ModelScope 的步骤

1. **发布到 PyPI（推荐）** 或把代码 push 到公开 GitHub 仓库。
   - 若只在本地/内网用，可打包成 `.whl` 或 `.tgz` 直接上传到 ModelScope。
2. 在 ModelScope MCP 广场创建「自定义 MCP」，托管类型选择 **「可托管部署」**。
3. 配置安装命令（示例，根据你实际发布方式选择一种）：

**PyPI 方式（最标准）：**
```json
{
  "command": "uvx",
  "args": ["free-llm-collection-mcp"],
  "env": {
    "FREE_LLM_MCP_TRANSPORT": "stdio",
    "OPENROUTER_API_KEY": "<在此填入你的OpenRouter密钥>",
    "GEMINI_API_KEY": "xxxx"
  }
}
```

**GitHub 源码方式：**
```json
{
  "command": "uvx",
  "args": [
    "--from", "git+https://github.com/<your-username>/free-llm-collection-mcp.git",
    "free-llm-collection-mcp"
  ],
  "env": {
    "FREE_LLM_MCP_TRANSPORT": "stdio",
    "OPENROUTER_API_KEY": "<在此填入你的OpenRouter密钥>"
  }
}
```

**直接上传 whl 包方式：**
```json
{
  "command": "uvx",
  "args": ["/mcp-package/free-llm-collection-mcp-0.1.0-py3-none-any.whl"],
  "env": {
    "FREE_LLM_MCP_TRANSPORT": "stdio",
    "OPENROUTER_API_KEY": "<在此填入你的OpenRouter密钥>"
  }
}
```

4. 环境变量里填上你实际拥有 key 的 provider（建议先只填 1~2 个，避免全部暴露）。
5. 保存后等待 ModelScope 后台完成自动托管部署。

### 4.3 本地打包自测

在 APP 根目录执行：
```bash
pip install build
python -m build
```

会在 `dist/` 下生成 `free-llm-collection-mcp-0.1.0-py3-none-any.whl`，可直接上传到 ModelScope。

> 注意：ModelScope 共享实例可能存在「免费额度耗尽」问题（APP 的 `MCP接入与体检规范.md` 里有提到）。
> 如果部署后连接正常但一调用就报 `free trial credits exhausted`，那是托管平台额度问题，不是本服务问题。

---

## 五、在 APP 里怎么用

AI 现在可以自助使用这些免费模型，例如对它说：
- 「列出所有免费 LLM provider 及限速」→ 调用 `list_providers`
- 「搜一下支持中文的免费模型」→ 调用 `search_models`
- 「用 OpenRouter 的 `openai/gpt-oss-120b:free` 帮我写一段 Python 快速排序」→ 调用 `chat`

### 关于 API Key
`chat` 直连上游，**需要对应 provider 的 key**：
- 调用时显式传 `api_key` 参数；或
- 在**启动前**设置好环境变量（推荐，最省事）。

环境变量映射（provider 子串 → 变量名，见 `free_llm_collection.py` 的 `PROVIDER_ENV`）：

| Provider | 环境变量 |
|---|---|
| SiliconFlow | `SILICONFLOW_API_KEY` |
| OpenRouter | `OPENROUTER_API_KEY` |
| Gemini | `GEMINI_API_KEY` |
| Groq | `GROQ_API_KEY` |
| HuggingFace | `HF_TOKEN` |
| GitHub Models | `GITHUB_TOKEN` |
| NVIDIA | `NVIDIA_API_KEY` |
| ModelScope | `MODELSCOPE_API_KEY` |
| Mistral | `MISTRAL_API_KEY` |
| … | 其余见 `free_llm_collection.py` |

本地设置示例（在运行 `start_free_llm_mcp.bat` 的终端里先设）：
```bat
set OPENROUTER_API_KEY=<在此填入你的OpenRouter密钥>
set GEMINI_API_KEY=xxxx
```

---

## 六、环境变量（可选）

| 变量 | 默认 | 说明 |
|---|---|---|
| `FREE_LLM_MCP_TRANSPORT` | `stdio` | 传输方式：`stdio`（命令行/托管）/ `streamable-http`（本地 APP） |
| `FREE_LLM_MCP_HOST` | `127.0.0.1` | streamable-http 监听地址 |
| `FREE_LLM_MCP_PORT` | `8765` | streamable-http 监听端口（若被占用，改这里并同步改 `mcp.json` 的 `url`） |
| `FREE_LLM_CACHE_DIR` | 模块所在目录 | 缓存目录；托管环境建议设为 `/tmp` 或一个可写目录 |

---

## 七、已知限制 / 排错

1. **本地 APP 必须先启动服务**：`Free-LLM合集` 是本地 HTTP 服务，没跑 `start_free_llm_mcp.bat` 时调用会失败。
2. **APP 代理 POST 超时 30s**：`server.js` 对 MCP 的 POST 保留 30s 超时。部分免费模型首字较慢（冷启动/长推理）可能超时被代理掐断（返回 504）。
   - 建议先用 `list_providers` / `search_models` 做发现（快）；
   - `chat` 优先用响应快的 provider；如需更长超时，可改 `server.js` 第 240 行 `options.timeout = 30000`。
3. **首次拉取 `Taple.json` 需联网**：会缓存到本地，之后离线也能用缓存。
4. **验证**：可用 APP 的 `mcp-healthcheck.js`（`--direct` 直连 `http://127.0.0.1:8765/mcp`）做握手体检；
   或浏览器硬刷新后在 APP 里直接试一次 `list_providers`。
5. **端口冲突**：若 8765 被占用，改 `FREE_LLM_MCP_PORT` 并同步 `mcp.json` 的 `url` 端口。

---

## 八、停止

- 关闭 `start_free_llm_mcp.bat` 的窗口即停止本地服务；
- APP 侧可在 `mcp.json` 把 `Free-LLM合集` 的 `disabled` 改为 `true` 临时停用（无需停进程）。
