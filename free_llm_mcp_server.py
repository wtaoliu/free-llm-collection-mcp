#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Free-LLM-Collection MCP Server（Python 版，同时支持本地 HTTP 与 ModelScope 托管）
================================================================================
把 https://github.com/for-the-zero/Free-LLM-Collection 的「免费大模型 API 合集」
做成一个本地 MCP Server。

两种接入方式：
  1. stdio（默认）：命令行拉起，供 Claude Desktop / Cursor / WorkBuddy /
     ModelScope MCP 广场「自定义 MCP」托管部署使用。
  2. streamable-http：在 127.0.0.1:8765/mcp 监听，供「专家智能体」APP 的 server.js 代理接入。
     本地使用时，在 start_free_llm_mcp.bat 里已默认设置 FREE_LLM_MCP_TRANSPORT=streamable-http。

工具能力：
  - list_providers()  列出所有免费 provider 及其 BaseURL / 限速
  - list_models(p)    列出某个 provider 下的全部模型 id
  - search_models(q)  按名称 / provider / 能力关键字搜索免费模型
  - chat(...)         直连某个 provider 的 OpenAI 兼容 endpoint 发起对话
  - refresh_data()    强制从 GitHub 重新拉取最新的 Taple.json

环境变量：
  FREE_LLM_MCP_HOST       监听地址（streamable-http 时默认 127.0.0.1）
  FREE_LLM_MCP_PORT       监听端口（streamable-http 时默认 8765）
  FREE_LLM_MCP_TRANSPORT  传输方式：stdio（默认）/ streamable-http
  SILICONFLOW_API_KEY / OPENROUTER_API_KEY / GEMINI_API_KEY … 各 provider 的 key（见 free_llm_collection.PROVIDER_ENV）

数据来源：仓库根目录的 Taple.json（结构化表格），首次启动拉取并本地缓存。
"""
import os
import json
import inspect

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # pragma: no cover
    raise SystemExit("缺少依赖：请先 `pip install -r free_llm_mcp_requirements.txt`，见 Free-LLM-MCP接入说明.md")

from free_llm_collection import (
    load_providers,
    resolve_provider,
    resolve_key,
    PROVIDER_ENV,
)

HOST = os.environ.get("FREE_LLM_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("FREE_LLM_MCP_PORT", "8765"))

# 兼容不同 mcp 版本对 host/port 的传参方式（构造参数 or settings 属性）
try:
    params = inspect.signature(FastMCP.__init__).parameters
    if "host" in params and "port" in params:
        mcp = FastMCP("free-llm-collection", host=HOST, port=PORT)
    else:
        mcp = FastMCP("free-llm-collection")
        try:
            mcp.settings.host = HOST
            mcp.settings.port = PORT
        except Exception:
            pass
except Exception:
    mcp = FastMCP("free-llm-collection")


@mcp.tool()
def list_providers(refresh: bool = False) -> str:
    """列出 Free-LLM-Collection 中所有免费 LLM provider，含 BaseURL 与限速。
    refresh=True 时强制从 GitHub 重新拉取最新数据。"""
    try:
        provs = load_providers(force=refresh)
    except Exception as e:
        return f"加载失败: {e}"
    if not provs:
        return "未解析到任何 provider。"
    lines = [f"共 {len(provs)} 个免费 provider：\n"]
    for p in provs:
        lines.append(
            f"• {p['name']}\n  BaseURL: {p['base_url'] or '(无)'}\n"
            f"  限速: {p['rate_limit'] or '(未知)'}\n  模型数: {len(p['models'])}"
        )
    return "\n".join(lines)


@mcp.tool()
def list_models(provider: str) -> str:
    """列出某个 provider 下的全部模型 id。provider 可用名称或 BaseURL（支持模糊匹配）。"""
    provs = load_providers()
    p = resolve_provider(provs, provider)
    if not p:
        return f"未找到 provider: {provider}\n可用: " + ", ".join(x["name"] for x in provs)
    if not p["models"]:
        return f"{p['name']} 没有解析到模型（可能需直接查看 BaseURL）。"
    return f"{p['name']} 共 {len(p['models'])} 个模型：\n" + "\n".join(f"  - {m}" for m in p["models"])


@mcp.tool()
def search_models(query: str, limit: int = 20) -> str:
    """按关键字（模型 id / provider 名称 / 能力词）搜索免费模型，返回 provider、BaseURL、model id。"""
    provs = load_providers()
    q = query.lower()
    results = []
    for p in provs:
        name_hit = q in p["name"].lower()
        for m in p["models"]:
            if name_hit or q in m.lower():
                results.append((p["name"], p["base_url"], m))
    results = results[:limit]
    if not results:
        return f"未找到匹配 '{query}' 的免费模型。"
    body = "\n".join(f"  {p} | {b} | {m}" for (p, b, m) in results)
    return f"找到 {len(results)} 个匹配（上限 {limit}）：\n{body}"


@mcp.tool()
def chat(
    provider: str,
    model: str,
    prompt: str,
    system: str = "",
    temperature: float = 0.7,
    api_key: str = "",
    api_base: str = "",
) -> str:
    """直连某个免费 provider 的 OpenAI 兼容 endpoint 发起对话（不走代理，直连上游）。
    provider: list_providers 中的名称或 BaseURL（支持模糊匹配）
    model:    模型 id（来自 list_models / search_models）
    prompt:   用户消息内容
    system:   可选系统提示词
    temperature: 采样温度，默认 0.7
    api_key:  可选；缺省时按 provider 读取对应环境变量（见说明文档映射）
    api_base: 可选；覆盖该 provider 的 BaseURL
    """
    import urllib.request
    import urllib.error

    provs = load_providers()
    p = resolve_provider(provs, provider)
    if not p:
        return f"未找到 provider: {provider}\n可用: " + ", ".join(x["name"] for x in provs)
    base = (api_base or p["base_url"]).rstrip("/")
    if not base:
        return f"{p['name']} 缺少 BaseURL，请用 api_base 传入。"

    key = resolve_key(p, api_key)
    if not key:
        mapping = {sub: env for sub, env in PROVIDER_ENV}
        return (
            f"未提供 api_key，且未在环境变量中找到 {p['name']} 的 key。\n"
            f"请设置对应环境变量后重试，或在调用时传入 api_key。\n"
            f"已知映射（子串->环境变量）: {json.dumps(mapping, ensure_ascii=False)}"
        )

    url = base + "/chat/completions"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload = {"model": model, "messages": messages, "temperature": temperature}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        return out["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", "ignore")[:600]
        except Exception:
            pass
        return f"HTTP 错误 {e.code}：{detail}"
    except Exception as e:
        return f"调用失败: {e}"


@mcp.tool()
def refresh_data() -> str:
    """强制从 GitHub 重新拉取最新的 Taple.json 并刷新本地缓存。"""
    try:
        provs = load_providers(force=True)
    except Exception as e:
        return f"刷新失败: {e}"
    return f"已刷新，共 {len(provs)} 个 provider。"


def main():
    transport = os.environ.get("FREE_LLM_MCP_TRANSPORT", "stdio")
    # stdio：命令行托管部署的默认方式（ModelScope / Cursor / Claude Desktop 等）
    # streamable-http：供「专家智能体」APP 的 server.js 代理经 url 接入
    if transport == "streamable-http":
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
