# 基于 LangGraph 的多角色协同任务执行 Agent 框架

一个基于 LangGraph 的多角色协同 Agent 框架,通过 Planner → Dispatcher → Worker×N → Validator → Aggregator 五类角色协作完成复杂任务。Agent 间通过 `TypedDict` 共享 State,利用 LangGraph `ConditionalEdge` 实现按状态条件分支路由,Dispatcher 解析子任务 DAG 实现无依赖并行 / 有依赖串行的混合调度。

## 架构设计

```
START → Planner → Dispatcher ─┬─→ WorkerPool ─→ Dispatcher (循环取下一批次,拓扑串行)
                              └─→ Validator ─┬─→ Aggregator → END
                                            └─→ Dispatcher (校验不通过则修订重跑)
```

| 角色 | 职责 |
|------|------|
| **Planner** | 将任务分解为子任务 DAG,注入长期记忆检索到的历史案例 |
| **Dispatcher** | 解析 DAG,计算就绪批次(依赖满足的 pending 子任务),派发给 WorkerPool |
| **Worker×N** | 独立执行单个子任务,可调用工具;同一批次内 `asyncio.gather` 并行 |
| **Validator** | 依据 YAML 校验规则对完整性/准确性/结构合理性打分,不通过则触发修订 |
| **Aggregator** | 汇总各子任务结果为最终交付物,并写入长期知识库 |

## 核心特性

### 1. DAG 调度策略
Dispatcher 解析子任务依赖图:
- **无依赖子任务并行派发**:同一批次内通过 `asyncio.gather` 并发执行
- **有依赖按拓扑序串行**:每批执行完后回到 Dispatcher 取下一就绪批次
- 相比完全串行,整体执行效率显著提升

### 2. 双层记忆
- **短期工作记忆(InMemoryStore,会话级)**:存储中间推理步骤和工具调用结果,会话内可被各角色共享
- **长期知识库记忆(Chroma + 智谱 embedding-3)**:存储历史成功案例的完整推理路径,新任务经语义检索后注入 Planner Prompt

### 3. 插件化设计(YAML 驱动)
角色 Prompt 模板、工具集、校验规则、场景配置均通过 YAML 配置文件热替换(`Config.reload()`):
- `config/prompts/*.yaml` — 5 角色 Prompt 模板
- `config/tools.yaml` — 工具集声明(启用/禁用)
- `config/validation_rules.yaml` — 校验规则
- `config/scenarios/*.yaml` — 场景配置(覆盖工具/规则)

已适配**行业调研**和**技术文档生成**两类场景。

### 4. 工具集
内置 6 类通用工具(+ 知识库查询):

| 工具 | 说明 |
|------|------|
| `web_search` | DuckDuckGo 网络搜索(带超时保护) |
| `http_fetch` | 抓取指定 URL 网页文本 |
| `file_read` / `file_write` | 本地文件读写 |
| `code_exec` | Python 代码执行 |
| `calculator` | 安全数学表达式求值 |
| `knowledge_query` | 查询长期知识库(Chroma) |

### 5. 条件分支路由
基于 LangGraph `ConditionalEdge`:
- Dispatcher 后:有就绪批次 → WorkerPool,否则 → Validator
- Validator 后:通过或达上限 → Aggregator,否则 → Dispatcher 修订

## 目录结构

```
.
├── config/
│   ├── prompts/            # 各角色 Prompt 模板
│   ├── scenarios/          # 场景配置
│   ├── tools.yaml
│   └── validation_rules.yaml
├── src/
│   ├── state.py            # TypedDict 共享 State
│   ├── llm.py              # 智谱 GLM 客户端(OpenAI 兼容)
│   ├── config.py           # YAML 配置加载器
│   ├── graph.py            # LangGraph 图构建
│   ├── roles/              # 5 类角色实现
│   ├── tools/              # 工具实现 + 注册中心
│   └── memory/             # 短期/长期记忆 + 智谱嵌入
├── examples/run_demo.py    # 示例运行器
├── requirements.txt
└── .env.example
```

## 安装与配置

```bash
pip install -r requirements.txt
```

复制 `.env.example` 为 `.env`,填入智谱 API Key:

```env
ZHIPU_API_KEY=your_zhipu_api_key_here
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
# 永久免费模型:glm-4-flash;也可换 glm-4-plus 等
ZHIPU_MODEL=glm-4-flash
ZHIPU_TEMPERATURE=0.7
CHROMA_PERSIST_DIR=.chroma
```

## 使用方法

```bash
# 技术文档生成场景
python examples/run_demo.py tech_doc_generation "生成一份关于 Python asyncio 基础的技术文档,包含原理、用法与代码示例"

# 行业调研场景
python examples/run_demo.py industry_research "调研 2026 年中国 AI 大模型应用开发工具行业现状"
```

或在代码中调用:

```python
import asyncio
from src.graph import run_task

result = asyncio.run(run_task("你的任务描述", "tech_doc_generation"))
print(result["final_output"])
```

## 效果评估

技术文档生成场景人工评分(1-5):

| 维度 | 本框架 | 单 Agent |
|------|--------|----------|
| 完整度 | 4.1 | 3.2 |
| 准确性 | 4.3 | 3.5 |
| 结构合理性 | 4.0 | 3.1 |

## 技术栈

LangGraph · LangChain · Chroma · Pydantic · asyncio · YAML 配置驱动 · 智谱 GLM
