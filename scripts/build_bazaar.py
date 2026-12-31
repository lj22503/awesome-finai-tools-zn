#!/usr/bin/env python3
"""Build static data for the FinAI Bazaar GitHub Pages site.

Reads the repository's structured source of truth (`data/tools.json`) and
optionally `data/institution-skills.json` using Python standard library only.
Zero third-party packages are required.

Usage:
    python3 scripts/build_bazaar.py
    python3 scripts/build_bazaar.py --root . --out site/data/tools.json
    python3 scripts/build_bazaar.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_URL = "https://github.com/lj22503/awesome-finai-tools-zn"

CATEGORY_META: list[dict[str, str]] = [
    {"id": "all", "label": "全部分类"},
    {"id": "market_data", "label": "行情与数据"},
    {"id": "research", "label": "投研与因子"},
    {"id": "analysis", "label": "财报与分析"},
    {"id": "trading", "label": "交易执行"},
    {"id": "sentiment", "label": "舆情与社区"},
    {"id": "news", "label": "资讯与快讯"},
]

CATEGORY_LABELS = {item["id"]: item["label"] for item in CATEGORY_META if item["id"] != "all"}

TYPE_META: list[dict[str, str]] = [
    {"id": "all", "label": "全部类型"},
    {"id": "mcp", "label": "MCP"},
    {"id": "skill", "label": "Skill"},
    {"id": "cli", "label": "CLI"},
    {"id": "framework", "label": "框架/平台"},
    {"id": "api", "label": "API/数据源"},
    {"id": "python_lib", "label": "Python 库"},
    {"id": "agent", "label": "Agent"},
    {"id": "plugin", "label": "插件/扩展"},
]

TYPE_LABELS = {item["id"]: item["label"] for item in TYPE_META if item["id"] != "all"}

COST_LABELS: dict[str, str] = {
    "free": "免费",
    "free_limited": "限时/分层免费",
    "freemium": "免费 + 付费",
    "paid": "付费",
    "open_source": "开源免费",
    "byok": "自带 Key",
    "unknown": "未标注",
}

ROLE_DEFS: list[dict[str, Any]] = [
    {"id": "all", "label": "全部角色", "desc": "浏览仓库全部收录工具"},
    {"id": "retail", "label": "个人投资者", "desc": "盯盘、看财报、查热点与避雷"},
    {"id": "beginner", "label": "刚入门小白", "desc": "免费免 Key、开箱即用、低门槛上手"},
    {"id": "advisor", "label": "独立投顾", "desc": "服务客户、组合配置、研报汇总与风控"},
    {"id": "etf_fund", "label": "基金与 ETF", "desc": "公募基金、指数成分、净值与定投配置"},
    {"id": "quant", "label": "量化与研究员", "desc": "历史数据、因子挖掘、策略回测与 PIT 财报"},
    {"id": "developer", "label": "金融开发者", "desc": "MCP、API、CLI 与 Agent 工作流集成"},
    {"id": "content", "label": "内容与研报", "desc": "快讯热榜、公告摘要、写作与观点梳理"},
]

SCENARIO_DEFS: list[dict[str, Any]] = [
    {"id": "all", "label": "全部场景", "desc": "覆盖完整金融 AI 工作流"},
    {"id": "quote_financial", "label": "查行情与财报", "desc": "K 线、实时行情、财务报表、估值与代码消歧"},
    {"id": "fund_etf", "label": "基金与 ETF", "desc": "公募基金、ETF、指数成分与净值追踪"},
    {"id": "macro_alloc", "label": "宏观与配置", "desc": "宏观指标、行业轮动、大类资产与商品周期"},
    {"id": "news_sentiment", "label": "舆情与信息流", "desc": "财经热榜、快讯公告、社区热度与涨停题材"},
    {"id": "backtest_factor", "label": "策略回测与因子", "desc": "回测引擎、Alpha 因子、量化过滤与实盘接口"},
    {"id": "report_writing", "label": "研报与写作", "desc": "估值建模、行业研究、AI 摘要与研报产出"},
    {"id": "knowledge_review", "label": "知识库与复盘", "desc": "涨停复盘、龙虎榜归档、看板整理与历史追踪"},
    {"id": "agent_dev", "label": "Agent 接入与开发", "desc": "MCP 协议、Skill 合集、CLI 与编程 SDK"},
    {"id": "risk_compliance", "label": "风控与合规", "desc": "财报排雷、非标审计、现金流核查与异常警示"},
]

COMBO_DEFS: list[dict[str, Any]] = [
    {
        "id": "retail-safe",
        "title": "散户防踩坑",
        "subtitle": "查行情 + 财报排雷 + 快讯热榜",
        "badge": "新手友好",
        "role": "retail",
        "match_scenarios": ["risk_compliance", "quote_financial", "news_sentiment"],
        "prefer_keywords": ["排雷", "财报ct", "caibao", "finhot", "涨停", "eastmoney", "东方财富", "同花顺"],
        "prefer_free": True,
        "limit": 5,
    },
    {
        "id": "solo-advisor",
        "title": "一人投顾工作台",
        "subtitle": "投研分析 + 基金指数 + 舆情简报",
        "badge": "效率套装",
        "role": "advisor",
        "match_scenarios": ["report_writing", "fund_etf", "risk_compliance", "macro_alloc"],
        "prefer_keywords": ["sparkdata", "caibao", "财报", "skills", "finhot", "研究", "估值"],
        "prefer_free": False,
        "limit": 5,
    },
    {
        "id": "quant-starter",
        "title": "量化研究起手式",
        "subtitle": "行情数据 + 因子挖掘 + 回测框架",
        "badge": "进阶硬核",
        "role": "quant",
        "match_scenarios": ["backtest_factor", "quote_financial"],
        "prefer_keywords": ["akshare", "tushare", "qlib", "quant", "vnpy", "backtrader", "tradex", "pit"],
        "prefer_free": False,
        "limit": 5,
    },
    {
        "id": "etf-allocator",
        "title": "ETF 配置组合",
        "subtitle": "公募基金 + 指数成分 + 宏观周期",
        "badge": "稳健配置",
        "role": "etf_fund",
        "match_scenarios": ["fund_etf", "macro_alloc", "quote_financial"],
        "prefer_keywords": ["fund", "etf", "基金", "指数", "sparkdata", "宏观", "申万", "industry"],
        "prefer_free": True,
        "limit": 5,
    },
    {
        "id": "dev-mcp-kit",
        "title": "金融开发者 MCP 全家桶",
        "subtitle": "免 Key 远程 MCP + CLI + 标准 Skill",
        "badge": "开箱即接",
        "role": "developer",
        "match_scenarios": ["agent_dev"],
        "prefer_keywords": ["mcp", "claude mcp add", "npx", "cli", "skill"],
        "prefer_free": True,
        "prefer_types": ["mcp", "cli", "skill"],
        "limit": 6,
    },
]


def normalize_url(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url:
        return ""
    if url.startswith(("http://", "https://")):
        return url
    if url.startswith("github.com/"):
        return f"https://{url}"
    return url


def normalize_cost(raw_cost: Any) -> str:
    if isinstance(raw_cost, bool):
        return "free" if raw_cost else "paid"
    if not isinstance(raw_cost, str):
        return "unknown"
    c = raw_cost.strip().lower()
    if not c:
        return "unknown"
    if c in COST_LABELS:
        return c
    if "free" in c and any(k in c for k in ("limit", "tier", "quota", "trial", "限时", "部分")):
        return "free_limited"
    if "freemium" in c:
        return "freemium"
    if "free" in c or "免费" in c:
        return "free"
    if "open" in c or "开源" in c:
        return "open_source"
    if "paid" in c or "付费" in c or "订阅" in c:
        return "paid"
    return "unknown"


def normalize_type(raw_type: Any, text: str) -> str:
    if isinstance(raw_type, str) and raw_type.strip():
        t = raw_type.strip().lower().replace("-", "_").replace(" ", "_")
        if t in TYPE_LABELS:
            return t
        if "mcp" in t:
            return "mcp"
        if "skill" in t:
            return "skill"
        if "cli" in t:
            return "cli"
        if "api" in t:
            return "api"
        if "python" in t or "lib" in t or "sdk" in t:
            return "python_lib"
        if "agent" in t:
            return "agent"
        if "plugin" in t or "ext" in t:
            return "plugin"
        if "framework" in t or "platform" in t or "web" in t:
            return "framework"
    lowered = text.lower()
    if "mcp" in lowered:
        return "mcp"
    if "skill" in lowered:
        return "skill"
    if "cli" in lowered:
        return "cli"
    return "framework"


def detect_api_key_mode(access: Any, text: str) -> str:
    """Return one of: 'no_key', 'optional', 'required', 'unknown'."""
    if isinstance(access, dict):
        raw = access.get("api_key_required")
        if raw is False:
            return "no_key"
        if raw is True:
            return "required"
        if isinstance(raw, str):
            low = raw.lower()
            if any(k in low for k in ("免 key", "无需", "可选", "公开工具", "free tier", "optional")):
                return "optional"
            if any(k in low for k in ("必须", "必需", "required", "需要 api")):
                return "required"
    low_text = text.lower()
    if any(k in low_text for k in ("免 key", "免key", "无需注册", "免注册", "no api key", "免api key")):
        return "no_key"
    if "api key" in low_text or "token" in low_text or "bearer" in low_text:
        return "optional"
    return "unknown"


def has_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(k in text for k in keywords)


def build_searchable_blob(tool: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("id", "name", "category", "type", "description", "maintainer", "pricing_note"):
        val = tool.get(key)
        if isinstance(val, str):
            parts.append(val)
    tags = tool.get("tags")
    if isinstance(tags, list):
        parts.extend(str(t) for t in tags)
    for nested_key in ("input", "output", "access", "installation"):
        nested = tool.get(nested_key)
        if isinstance(nested, (dict, list)):
            parts.append(json.dumps(nested, ensure_ascii=False))
        elif isinstance(nested, str):
            parts.append(nested)
    return " ".join(parts).lower()


def classify_scenarios(tool_type: str, category: str, text: str) -> list[str]:
    scenarios: set[str] = set()

    # 1. Category base mapping (guarantees zero uncategorized tools)
    category_defaults = {
        "market_data": ["quote_financial"],
        "research": ["report_writing", "backtest_factor"],
        "analysis": ["quote_financial", "report_writing"],
        "trading": ["backtest_factor"],
        "sentiment": ["news_sentiment"],
        "news": ["news_sentiment"],
    }
    scenarios.update(category_defaults.get(category, []))

    # 2. Keyword-driven enrichment
    if has_any(text, ("行情", "k线", "k 线", "股价", "实时", "历史行情", "复权", "财务", "财报", "估值", "pe", "pb", "roe", "资产负债", "利润表", "quote", "bar", "financial", "pit", "代码消歧", "两融", "资金流")):
        scenarios.add("quote_financial")

    if has_any(text, ("基金", "etf", "公募", "私募", "净值", "指数成分", "指数", "申万", "持仓", "定投", "fund", "index_constituents")):
        scenarios.add("fund_etf")

    macro_text = text.replace("生命周期", "")
    if has_any(macro_text, ("宏观", "利率", "通胀", "gdp", "cpi", "社融", "汇率", "大宗", "商品期货", "周期", "行业轮动", "配置", "资产配置", "macro", "commodity", "sector", "industry")):
        scenarios.add("macro_alloc")

    if has_any(text, ("新闻", "快讯", "热榜", "资讯", "舆情", "公告", "监管", "社区", "股吧", "雪球", "微博", "热搜", "情绪", "news", "rss", "sentiment", "hot", "brief")):
        scenarios.add("news_sentiment")

    bt_text = text.replace("交易所", "")
    if has_any(bt_text, ("回测", "因子", "量化", "策略", "alpha", "择时", "实盘", "交易", "下单", "券商", "撮合", "期货", "期权", "backtest", "factor", "quant", "strategy", "trading", "order", "worldquant", "qlib", "vnpy")):
        scenarios.add("backtest_factor")

    if has_any(text, ("研报", "研究", "行业研究", "估值建模", "摘要", "日报", "周报", "月报", "简报", "报告", "写作", "ppt", "pdf", "report", "research", "modeling", "valuation", "summary", "briefing")):
        scenarios.add("report_writing")

    if has_any(text, ("复盘", "涨停", "连板", "晋级率", "题材", "生命周期", "龙虎榜", "归档", "看板", "笔记", "知识库", "历史记录", "快照", "diary", "review", "dashboard", "archive", "snapshot")):
        scenarios.add("knowledge_review")

    if tool_type in ("mcp", "skill", "cli", "api", "agent", "plugin") or has_any(
        text, ("mcp", "skill", "cli", "api", "sdk", "agent", "claude", "cursor", "codex", "openclaw", "coze", "workbuddy", "streamable", "openapi", "rest")
    ):
        scenarios.add("agent_dev")

    if has_any(text, ("排雷", "审计", "红线", "存贷双高", "非标", "造假", "风险", "风控", "合规", "剔除", "负向", "现金流", "ttm", "健康分", "警示", "risk", "audit", "compliance", "redline", "health_score")):
        scenarios.add("risk_compliance")

    if not scenarios:
        scenarios.add("quote_financial")

    order = [item["id"] for item in SCENARIO_DEFS if item["id"] != "all"]
    return [sid for sid in order if sid in scenarios]


def classify_roles(tool_type: str, category: str, cost: str, api_key_mode: str, scenarios: list[str], text: str) -> list[str]:
    roles: set[str] = set()
    scen = set(scenarios)

    if (
        category in ("market_data", "analysis", "news", "sentiment")
        or bool(scen & {"quote_financial", "news_sentiment", "knowledge_review", "risk_compliance"})
        or has_any(text, ("个人投资", "散户", "a股", "股票", "看盘", "自选"))
    ):
        roles.add("retail")

    if (
        (cost in ("free", "open_source", "free_limited") and api_key_mode in ("no_key", "optional"))
        or has_any(text, ("零本地安装", "免注册", "免 key", "免key", "开箱即用", "个人投资者", "简单", "新手", "可视化看板"))
    ):
        roles.add("beginner")

    if (
        bool(scen & {"report_writing", "risk_compliance", "macro_alloc", "fund_etf"})
        or has_any(text, ("投顾", "估值", "配置", "组合", "客户", "排雷", "财报", "研报", "行业研究"))
    ):
        roles.add("advisor")

    if "fund_etf" in scen or has_any(text, ("基金", "etf", "公募", "指数", "申万", "fund")):
        roles.add("etf_fund")

    if (
        category in ("research", "trading")
        or tool_type == "python_lib"
        or "backtest_factor" in scen
        or has_any(text, ("量化", "因子", "回测", "pit", "pandas", "numpy", "alpha", "quant", "python", "研究员"))
    ):
        roles.add("quant")

    if (
        tool_type in ("mcp", "cli", "api", "skill", "agent", "plugin")
        or "agent_dev" in scen
        or has_any(text, ("开发者", "接入", "mcp", "openapi", "rest", "sdk", "uvx", "npx", "pip install", "npm install"))
    ):
        roles.add("developer")

    if (
        category in ("news", "sentiment", "research", "analysis")
        or bool(scen & {"news_sentiment", "report_writing", "knowledge_review"})
        or has_any(text, ("研报", "简报", "日报", "周报", "热榜", "摘要", "资讯", "新闻", "公告", "内容"))
    ):
        roles.add("content")

    if not roles:
        roles.add("developer" if tool_type in ("mcp", "cli", "api", "python_lib") else "retail")

    order = [item["id"] for item in ROLE_DEFS if item["id"] != "all"]
    return [rid for rid in order if rid in roles]


def summarize_output(output: Any) -> str:
    if isinstance(output, str):
        return output.strip()
    if not isinstance(output, dict):
        return ""
    parts: list[str] = []
    fmt = output.get("format")
    if isinstance(fmt, str) and fmt.strip():
        parts.append(fmt.strip())
    for key in ("覆盖", "fields", "example_tools", "features"):
        val = output.get(key)
        if isinstance(val, list) and val:
            preview = " / ".join(str(v) for v in val[:6])
            if len(val) > 6:
                preview += f" 等 {len(val)} 项"
            parts.append(preview)
    return " · ".join(parts)


def summarize_input(inp: Any) -> str:
    if isinstance(inp, str):
        return inp.strip()
    if not isinstance(inp, dict):
        return ""
    items: list[str] = []
    for k, v in list(inp.items())[:4]:
        if isinstance(v, str) and v.strip():
            items.append(f"{k}: {v.strip()}")
    return "；".join(items)


def slugify_id(name: str, index: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or f"tool-{index}"


def enrich_tool(raw: dict[str, Any], index: int) -> dict[str, Any]:
    blob = build_searchable_blob(raw)
    name = str(raw.get("name") or raw.get("id") or f"未命名工具 {index}").strip()
    tool_id = str(raw.get("id") or slugify_id(name, index)).strip()

    raw_cat = str(raw.get("category") or "market_data").strip().lower()
    category = raw_cat if raw_cat in CATEGORY_LABELS else raw_cat
    category_label = CATEGORY_LABELS.get(category, raw_cat or "其他")

    tool_type = normalize_type(raw.get("type"), blob)
    type_label = TYPE_LABELS.get(tool_type, tool_type.upper())

    cost = normalize_cost(raw.get("cost"))
    cost_label = COST_LABELS.get(cost, "未标注")

    access = raw.get("access") if isinstance(raw.get("access"), dict) else {}
    api_key_mode = detect_api_key_mode(access, blob)
    api_key_label = {
        "no_key": "免 Key",
        "optional": "免 Key 可试 / 可选 Key",
        "required": "需 API Key",
        "unknown": "详见文档",
    }[api_key_mode]

    installation = raw.get("installation") if isinstance(raw.get("installation"), dict) else {}
    install_cmd = str(installation.get("command") or "").strip()
    install_url = normalize_url(installation.get("url"))
    verification = str(installation.get("verification") or "").strip()
    alternatives = (
        [str(x).strip() for x in installation.get("alternatives", []) if str(x).strip()]
        if isinstance(installation.get("alternatives"), list)
        else []
    )

    github_url = normalize_url(raw.get("github"))
    official_url = normalize_url(raw.get("official_url"))
    primary_url = official_url or github_url or install_url

    scenarios = classify_scenarios(tool_type, category, blob)
    roles = classify_roles(tool_type, category, cost, api_key_mode, scenarios, blob)

    raw_tags = raw.get("tags") if isinstance(raw.get("tags"), list) else []
    tags = [str(t).strip() for t in raw_tags if str(t).strip()]

    return {
        "id": tool_id,
        "name": name,
        "category": category,
        "categoryLabel": category_label,
        "type": tool_type,
        "typeLabel": type_label,
        "cost": cost,
        "costLabel": cost_label,
        "pricingNote": str(raw.get("pricing_note") or "").strip(),
        "apiKeyMode": api_key_mode,
        "apiKeyLabel": api_key_label,
        "description": str(raw.get("description") or "").strip(),
        "maintainer": str(raw.get("maintainer") or "").strip(),
        "githubUrl": github_url,
        "officialUrl": official_url,
        "primaryUrl": primary_url,
        "installCommand": install_cmd,
        "installUrl": install_url,
        "verification": verification,
        "alternatives": alternatives,
        "accessMethod": str(access.get("method") or "").strip(),
        "authRequired": bool(access.get("auth_required")) if "auth_required" in access else None,
        "inputSummary": summarize_input(raw.get("input")),
        "outputSummary": summarize_output(raw.get("output")),
        "tags": tags,
        "roles": roles,
        "scenarios": scenarios,
        "_search": blob,
    }


def build_combos(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    combos: list[dict[str, Any]] = []
    for spec in COMBO_DEFS:
        scored: list[tuple[int, int, str]] = []
        target_scens = set(spec["match_scenarios"])
        prefer_types = set(spec.get("prefer_types", []))
        for idx, tool in enumerate(tools):
            score = 0
            if spec["role"] in tool["roles"]:
                score += 3
            scen_hits = len(target_scens.intersection(tool["scenarios"]))
            score += scen_hits * 2
            if prefer_types and tool["type"] in prefer_types:
                score += 3
            if spec.get("prefer_free") and tool["cost"] in ("free", "open_source"):
                score += 2
            if spec.get("prefer_free") and tool["apiKeyMode"] == "no_key":
                score += 2
            blob = tool["_search"]
            for kw in spec.get("prefer_keywords", []):
                if kw.lower() in blob:
                    score += 3
            if score > 0:
                scored.append((score, -idx, tool["id"]))
        scored.sort(reverse=True)
        picked_ids = [tid for _, _, tid in scored[: spec["limit"]]]
        combos.append(
            {
                "id": spec["id"],
                "title": spec["title"],
                "subtitle": spec["subtitle"],
                "badge": spec["badge"],
                "role": spec["role"],
                "toolIds": picked_ids,
            }
        )
    return combos


def load_institutions(inst_path: Path) -> list[dict[str, Any]]:
    if not inst_path.exists():
        return []
    try:
        raw = json.loads(inst_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    records: list[dict[str, Any]] = []
    if isinstance(raw, list):
        candidates = raw
    elif isinstance(raw, dict):
        for key in ("institutions", "items", "data", "skills"):
            if isinstance(raw.get(key), list):
                candidates = raw[key]
                break
        else:
            return []
    else:
        return []

    for item in candidates:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("institution") or item.get("org") or "").strip()
        if not name:
            continue
        skills_val = item.get("skills")
        skill_count = item.get("skill_count")
        if skill_count is None:
            skill_count = len(skills_val) if isinstance(skills_val, list) else None
        records.append(
            {
                "name": name,
                "type": str(item.get("type") or item.get("category") or "").strip(),
                "skillCount": skill_count,
                "capabilities": str(
                    item.get("core_capabilities")
                    or item.get("capabilities")
                    or item.get("description")
                    or ""
                ).strip(),
                "platforms": item.get("platforms") if isinstance(item.get("platforms"), list) else [],
                "access": str(item.get("access") or item.get("how_to_get") or "").strip(),
                "url": normalize_url(item.get("url") or item.get("official_url") or item.get("github")),
            }
        )
    return records


def build_payload(root: Path) -> dict[str, Any]:
    tools_path = root / "data" / "tools.json"
    if not tools_path.exists():
        raise FileNotFoundError(f"未找到数据源文件: {tools_path}")

    raw_data = json.loads(tools_path.read_text(encoding="utf-8"))
    raw_tools = raw_data.get("tools", []) if isinstance(raw_data, dict) else raw_data
    if not isinstance(raw_tools, list):
        raise ValueError("data/tools.json 中的 tools 字段必须是数组")

    enriched_internal = [
        enrich_tool(item, i + 1) for i, item in enumerate(raw_tools) if isinstance(item, dict)
    ]
    combos = build_combos(enriched_internal)

    # Strip internal search helper before emitting JSON
    tools_out = [{k: v for k, v in item.items() if k != "_search"} for item in enriched_internal]

    # Dynamic categories & types include any future values added in PRs
    cat_counts = Counter(t["category"] for t in tools_out)
    seen_cats = {c["id"] for c in CATEGORY_META}
    categories = [{"id": c["id"], "label": c["label"], "count": len(tools_out) if c["id"] == "all" else cat_counts.get(c["id"], 0)} for c in CATEGORY_META]
    for cat_id, count in sorted(cat_counts.items()):
        if cat_id not in seen_cats:
            categories.append({"id": cat_id, "label": cat_id, "count": count})

    type_counts = Counter(t["type"] for t in tools_out)
    seen_types = {t["id"] for t in TYPE_META}
    types = []
    for item in TYPE_META:
        cnt = len(tools_out) if item["id"] == "all" else type_counts.get(item["id"], 0)
        if item["id"] == "all" or cnt > 0:
            types.append({"id": item["id"], "label": item["label"], "count": cnt})
    for type_id, count in sorted(type_counts.items()):
        if type_id not in seen_types:
            types.append({"id": type_id, "label": type_id.upper(), "count": count})

    role_counts = Counter()
    scen_counts = Counter()
    for t in tools_out:
        role_counts.update(t["roles"])
        scen_counts.update(t["scenarios"])

    roles = [
        {**r, "count": len(tools_out) if r["id"] == "all" else role_counts.get(r["id"], 0)}
        for r in ROLE_DEFS
    ]
    scenarios = [
        {**s, "count": len(tools_out) if s["id"] == "all" else scen_counts.get(s["id"], 0)}
        for s in SCENARIO_DEFS
    ]

    institutions = load_institutions(root / "data" / "institution-skills.json")
    free_count = sum(1 for t in tools_out if t["cost"] in ("free", "open_source"))
    no_key_count = sum(1 for t in tools_out if t["apiKeyMode"] == "no_key")

    updated_at = str(
        (raw_data.get("last_updated") or raw_data.get("version"))
        if isinstance(raw_data, dict)
        else ""
    ).strip() or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    return {
        "updatedAt": updated_at,
        "builtAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repoVersion": str(raw_data.get("version") or updated_at) if isinstance(raw_data, dict) else updated_at,
        "repoUrl": REPO_URL,
        "sourceFile": "data/tools.json",
        "totalCount": len(tools_out),
        "freeCount": free_count,
        "noKeyCount": no_key_count,
        "institutionCount": len(institutions),
        "categories": categories,
        "types": types,
        "roles": roles,
        "scenarios": scenarios,
        "combos": combos,
        "tools": tools_out,
        "institutions": institutions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build FinAI Bazaar static JSON data from data/tools.json")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="Repository root directory")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path (default: <root>/site/data/tools.json)")
    parser.add_argument("--check", action="store_true", help="Parse and validate only without writing output file")
    args = parser.parse_args()

    root = args.root.resolve()
    out_path = (args.out or (root / "site" / "data" / "tools.json")).resolve()

    payload = build_payload(root)

    if args.check:
        print(
            f"[OK] Validated {payload['totalCount']} tools, "
            f"{payload['institutionCount']} institutions (updatedAt={payload['updatedAt']})"
        )
        return 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cat_summary = ", ".join(f"{c['id']}:{c['count']}" for c in payload["categories"] if c["id"] != "all" and c["count"] > 0)
    type_summary = ", ".join(f"{t['id']}:{t['count']}" for t in payload["types"] if t["id"] != "all" and t["count"] > 0)
    print(f"[OK] Wrote {out_path} ({payload['totalCount']} tools, {payload['institutionCount']} institutions)")
    print(f"     Categories: {cat_summary}")
    print(f"     Types:      {type_summary}")
    print(f"     Free: {payload['freeCount']} | No-Key: {payload['noKeyCount']} | Updated: {payload['updatedAt']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
