#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
free_llm_collection.py —— Free-LLM-Collection 数据层（不依赖 mcp）
负责拉取 / 缓存 / 解析 Taple.json，并做 provider 名称->key 的解析。
供 free_llm_mcp_server.py 导入使用，也可独立测试。
"""
import os
import json
import urllib.request

TAPLE_URL = "https://raw.githubusercontent.com/for-the-zero/Free-LLM-Collection/main/Taple.json"


def _cache_path() -> str:
    """返回缓存文件路径。可通过 FREE_LLM_CACHE_DIR 环境变量指定缓存目录，
    未指定则使用模块所在目录（保持本地 APP 用法兼容）。"""
    custom_dir = os.environ.get("FREE_LLM_CACHE_DIR", "")
    if custom_dir:
        os.makedirs(custom_dir, exist_ok=True)
        return os.path.join(custom_dir, "Taple.cache.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "Taple.cache.json")

# provider 名称(子串) -> 默认读取的环境变量名（chat 时取 API key 用）
PROVIDER_ENV = [
    ("SiliconFlow", "SILICONFLOW_API_KEY"),
    ("OpenRouter", "OPENROUTER_API_KEY"),
    ("Intern", "INTERN_API_KEY"),
    ("Gemini", "GEMINI_API_KEY"),
    ("Cohere", "COHERE_API_KEY"),
    ("Bigmodel", "BIGMODEL_API_KEY"),
    ("Github Models", "GITHUB_TOKEN"),
    ("NVIDIA", "NVIDIA_API_KEY"),
    ("LLM7", "LLM7_API_KEY"),
    ("ModelScope", "MODELSCOPE_API_KEY"),
    ("Kilo", "KILO_API_KEY"),
    ("HuggingFace", "HF_TOKEN"),
    ("Groq", "GROQ_API_KEY"),
    ("Celebras", "CEREBRAS_API_KEY"),
    ("Mistral", "MISTRAL_API_KEY"),
    ("OpenCode", "OPENCODE_API_KEY"),
    ("DXNT", "DXNT_API_KEY"),
    ("Agens", "AGNES_API_KEY"),
    ("Cloudflare", "CLOUDFLARE_API_TOKEN"),
    ("SenseNova", "SENSENOVA_API_KEY"),
]


def _parse_taple(data: dict) -> list:
    """把 Taple.json 解析成 provider 列表。

    heads.col 顺序固定为: [名称, BaseURL, 模型, 请求速率]
    cells 键为 "行-列"，值为 [文本, 是否父行(bool), 父引用("parent"|坐标|null)]
    """
    cells = data.get("cells", {})

    def cell(row: int, col: int):
        v = cells.get(f"{row}-{col}")
        return v if v else ["", False, None]

    providers = []
    # 1) 找 provider 主行：col0 是 parent 且文本非空
    for key, val in list(cells.items()):
        r, c = (int(x) for x in key.split("-"))
        text, is_parent, parent_ref = val[0], val[1], val[2]
        if c == 0 and is_parent and parent_ref == "parent" and text.strip():
            providers.append({
                "name": text.strip(),
                "base_url": cell(r, 1)[0].strip(),
                "rate_limit": cell(r, 3)[0].strip(),
                "row": r,
                "models": [],
            })

    prov_by_row = {p["row"]: p for p in providers}

    # 2) 主行自身的第一个模型（col2）
    for p in providers:
        m0 = cell(p["row"], 2)[0].strip()
        if m0:
            p["models"].append(m0)

    # 3) 子行：col0 为空且 parent_ref 指向某 provider 的 name 单元格 -> 取 col2 模型
    for key, val in list(cells.items()):
        r, c = (int(x) for x in key.split("-"))
        text, parent_ref = val[0], val[2]
        if c == 0 and text == "" and isinstance(parent_ref, str) and parent_ref not in ("parent",):
            pr = int(parent_ref.split("-")[0])
            p = prov_by_row.get(pr)
            if p:
                m = cell(r, 2)[0].strip()
                if m and m not in p["models"]:
                    p["models"].append(m)

    return providers


def load_providers(force: bool = False) -> list:
    """加载 provider 列表：优先本地缓存，失败/强制时从 GitHub 拉取。"""
    cache_path = _cache_path()
    data = None
    if not force and os.path.exists(cache_path):
        try:
            with open(cache_path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = None

    if data is None:
        req = urllib.request.Request(TAPLE_URL, headers={"User-Agent": "free-llm-mcp"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            try:
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
            except Exception:
                # 托管环境可能是只读文件系统，写缓存失败不应阻断服务
                pass
        except Exception as e:
            if os.path.exists(cache_path):
                with open(cache_path, encoding="utf-8") as f:
                    data = json.load(f)
            else:
                raise RuntimeError(f"无法获取 Taple.json: {e}")

    return _parse_taple(data)


def resolve_provider(providers: list, name_or_url: str):
    q = name_or_url.strip().lower()
    for p in providers:
        if q == p["name"].lower() or q == p["base_url"].lower():
            return p
    for p in providers:
        if q in p["name"].lower():
            return p
    return None


def resolve_key(provider: dict, explicit: str) -> str:
    if explicit:
        return explicit
    for sub, env in PROVIDER_ENV:
        if sub.lower() in provider["name"].lower():
            return os.environ.get(env, "")
    return ""
