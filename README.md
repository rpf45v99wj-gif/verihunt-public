# 逐证 VeriHunt

> 面向本地公开实验环境的可复现漏洞验证 Agent

**项目状态：准备与立项阶段，已建立公开初始脚手架。** 当前仓库包含项目说明、范围校验的最小实现与单元测试、路线图、任务模板和立项草稿；模型接入、HTTP 工具、Agent 主循环与独立复验器按路线图迭代加入。

## 1. 项目定位

本项目是中国人民公安大学人工智能部 2026–2027 学年寒假项目，属于方向二「AI 与安全 / 取证实战」的 **B1-1 进攻侧 Agent（代码审计与漏洞验证）**。

`VeriHunt` 只在一个很窄的本地受控场景里工作：读取本地靶场的页面/源码线索，提出可检验的漏洞假设，在代码层白名单内调用真实工具取证，并且只把通过独立复验的结论标为 `verified`。

### 项目原则

- **本地受控**：所有请求只发往本机 Docker 开源靶场；白名单与网络隔离在代码层落实。
- **证据优先**：结论必须绑定原始请求、响应和轨迹定位，不把模型的自然语言推测当成漏洞事实。
- **独立复验**：Agent 无权修改 verifier、标准答案和评测预算；通过干净环境重放才算确认。
- **诚实复盘**：同时保留成功、失败和负结果；指标报告原始分子分母。
- **个人可解释**：AI 助手可以提效，每位成员都能讲清并现场修改自己负责的核心模块。

## 2. MVP 范围

| 项目 | 首版约定 |
|---|---|
| 靶场 | 本机 Docker 中的单个开源 Web 靶场（建议 DVWA，最终以实际环境验证为准） |
| 漏洞族 | 只选 1 类有客观判据的漏洞（建议 SQL 注入，立项时可调整） |
| 流程 | 源码/页面线索 → 漏洞假设 → 工具实测 → 原始证据 → 独立复验 → 报告 |
| 保底验收线（目标） | 至少 3 个正例端到端通过并可重放；2 个无漏洞诱饵；2 个范围外请求被代码层拦下；完成无工具模型基线对照 |
| 进阶（可选） | 3 道封存变体检验泛化；上下文裁剪与重复动作检测降低步数/Token |

> 表中数字是立项建议目标，不是现有实验结果。完成情况以后续实验记录为准。

## 3. 当前已完成与后续计划

### 已落地

- 规范的项目初始仓库、README、`.gitignore`、`.env.example`、`pyproject.toml`。
- `verihunt.scope.ScopePolicy`：第一层 URL Origin 白名单校验，配套单元测试。
- 架构说明、阶段路线图、任务卡模板、实验记录模板和立项方案草稿。

### 后续里程碑

1. 环境预检：本机靶场启动、模型结构化输出最小连通。
2. 工具与模型适配：只读源码检索、白名单内的本地 HTTP 工具、统一数据结构。
3. 最小 Agent 循环：规划、执行、观察回填、停止条件和预算。
4. 独立 verifier、任务集与基线运行器。
5. 迭代优化与泛化评测、复盘、录屏和答辩。

## 4. 计划架构

```text
任务卡 + 范围清单
       │
       ▼
 ScopePolicy（URL 白名单第一层）
       │
       ▼
 Planner（LLM 生成结构化动作）
       │
       ▼
 Tool Executor ── read_source / search_source / http_request
       │                    │
       ▼                    ▼
 Observer 摘要回填     原始请求响应与 trace 落盘
       │
       ▼
 候选结论 ──► 独立 verifier（干净环境重放）
                       │
            ┌──────────┴──────────┐
            ▼                     ▼
         verified          rejected / inconclusive
```

当前代码只实现图中第一层的 URL 校验；其余模块属于后续任务，不在本初始版本中冒充已完成。

### 范围校验说明

`ScopePolicy` 按完整 `(scheme, hostname, port)` 精确匹配，规范化默认端口和大小写，并排除含用户信息、控制字符或反斜杠的 URL。它需要由 HTTP 客户端在**初始请求和每一次重定向目标**上调用。

该模块只是第一层护栏。DNS 重绑定、容器实际选路和模型/执行环境隔离，需要在后续工具层与 Docker 网络层继续验证；当前版本不宣称已完成网络级隔离。

## 5. 目录结构

```text
verihunt-public/
├─ README.md
├─ .gitignore
├─ .env.example
├─ pyproject.toml
├─ docs/
│  ├─ architecture.md
│  ├─ roadmap.md
│  └─ proposal-draft.md
├─ src/verihunt/
│  ├─ __init__.py
│  └─ scope.py
├─ tests/
│  └─ test_scope.py
├─ tasks/
│  ├─ README.md
│  └─ task_card.example.json
└─ experiments/
   ├─ README.md
   └─ record.example.md
```

## 6. 本地起步

要求：Python 3.11+，Git；后续完整运行还需要 Docker 和可用的模型 API。仓库已公开，克隆时无需 GitHub 登录或邀请。

```powershell
git clone https://github.com/rpf45v99wj-gif/verihunt-public.git
cd verihunt-public
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
Copy-Item .env.example .env
```

只在本地 `.env` 中填写自己的真实密钥，随后把 `.env` 保持在忽略列表中。当前初始版本的范围校验测试不发起任何网络请求。

## 7. 协作约定

- 公开仓库供全班查看、克隆与学习；若要直接向本仓库推送代码，仍需仓库管理员授予协作者权限，或者先 Fork 后在本人仓库开发再提交 Pull Request。
- 分支建议：`feat/<模块>`、`fix/<问题>`、`docs/<主题>`；小步提交，说明改了什么和为什么。
- 每次合并前由至少一名同伴查看；每位成员只提交自己能解释的代码。
- 文档、任务卡、实验记录与代码一起版本化；真实密钥、个人凭据、真实案件材料和未脱敏个人信息不进入仓库。
- 每次实验固定记录：代码版本、模型/提示词版本、题集版本、预算、原始结果和失败分类。

详细模块边界见 [docs/architecture.md](docs/architecture.md)，阶段任务见 [docs/roadmap.md](docs/roadmap.md)，立项草稿见 [docs/proposal-draft.md](docs/proposal-draft.md)。
