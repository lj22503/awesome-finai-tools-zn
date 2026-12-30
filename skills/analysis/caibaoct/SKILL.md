---
name: caibaoct
version: 2026-12-14
description: 查询沪深北 5,580+ 家 A 股公开法定财报排雷体检、跨年滚动 TTM 现金流分位、非标审计硬红线与申万九大周期商品期货双口径价差
triggers:
  - "帮我用财报CT排查这几只 A 股的财报硬红线和现金流质量"
  - "查询有色金属或基础化工行业的商品期货双口径加工价差"
---

# 财报CT (CaibaoCT)

## 能力描述

基于沪深北交易所公开法定定期报告、审计意见、卖方研报覆盖频次与商品期货结算价，提供纯客观排雷分级（`稳健` / `观察` / `高危` / `金融企业会计准则·暂不评分`；`高危` 严格仅由法定硬红线一票否决触发）、跨年滚动 TTM 同业现金流校准、存贷双高去噪与申万九大周期商品期货双口径价差查询。纯客观数据展示，不构成投资建议。

## 输入 / 输出

- **输入**：单只或多只 A 股 6 位代码 / 精确中文简称（如 `600519,002594`），或申万一级行业名（如 `有色金属`、`ALL`）。
- **输出**：JSON / Markdown 排雷摘要（含 `signal_level`、`primary_conclusion`、财报附注核查小节指引 `official_report_verify_hint`、巨潮原公告直链及 `#p=` 零隐私本机持仓对比沙盒链接）。

## 安装

```bash
claude mcp add --transport http caibaoct-ashare https://caibaoct.com/mcp
# 或本地零依赖 stdio 桥接 / Skill 安装：
npx -y caibaoct-mcp
npx skills add walkinginw/caibaoct
```

## 使用示例

```bash
curl -fsS "https://caibaoct.com/api/v1/stock/batch?codes=600519,002594,601899"
curl -fsS "https://caibaoct.com/api/v1/industry/radar?sector_or_chain=ALL"
```

## 注意事项

- 免注册、免 API Key 即开即用（匿名模式单次最多返回 5 只股票摘要并支持 `remaining_codes` 自动续查；可选免费无状态 `X-Plugin-Key` 解锁单次 10 只完整五维拆解）。
- 事前防未来函数存证包（`#0001` / `#0002` 连号 AES-256 + SHA-256 电子封条）公开托管于 `https://github.com/walkinginw/caibaoct/releases`。
