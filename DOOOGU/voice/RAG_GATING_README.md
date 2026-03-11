# RAG Confidence Gating Implementation

## 概述

已实现 RAG 置信度门控（Confidence Gating），防止 LLM 在检索未命中或低相关度时产生幻觉（hallucination）。

## 新增功能

### 1. 向量检索系统
- 使用 OpenAI `text-embedding-3-small` 生成文档 embeddings
- 实现基于余弦相似度的检索
- 支持文档分块（chunking）和重叠（overlap）

### 2. 置信度门控
- 检索后计算相似度分数
- **如果 top-1 score < THRESHOLD**：立即返回 fail-fast 响应，**不调用 LLM**
- **如果 top-1 score >= THRESHOLD**：传递检索到的上下文给 LLM

### 3. 明确的 RAG Contract
- LLM 只能使用检索到的上下文回答
- 如果上下文不足，必须明确说"知识库里没有"
- 禁止使用常识或通用知识补全答案

## 文件结构

```
voice/
├── rag_config.py              # 配置文件（阈值、参数等）
├── rag_retriever.py           # 向量检索器 + 置信度门控
├── realtime_voice_assistant_rag.py  # 集成到语音助手
├── test_rag_gating.py         # 测试脚本
└── RAG_GATING_README.md       # 本文档
```

## 配置参数

编辑 `voice/rag_config.py` 来调整参数：

### 核心参数

```python
# 最小置信度阈值（top-1 score 必须 >= 此值才调用 LLM）
RAG_CONFIDENCE_THRESHOLD = 0.35  # 默认 0.35，可根据测试结果调整

# 检索返回的 top-k 文档块数量
RAG_TOP_K = 3

# 传递给 LLM 的最大上下文长度（字符）
RAG_MAX_CONTEXT_LENGTH = 5000

# Fail-fast 时返回的消息
RAG_NO_ANSWER_MESSAGE = "I can't find this in the lab knowledge base. Please rephrase or ask a different question."
```

### 文档分块参数

```python
# 每个文档块的大小（字符）
CHUNK_SIZE = 500

# 相邻块之间的重叠（字符）
CHUNK_OVERLAP = 100
```

### 日志控制

```python
# 是否打印详细的检索日志
RAG_VERBOSE_LOGGING = True
```

## 使用方法

### 1. 自动集成

新的 RAG 系统已自动集成到 `RealtimeVoiceAssistantRAG` 中：

```python
from voice.realtime_voice_assistant_rag import RealtimeVoiceAssistantRAG

# 初始化（会自动加载文档并生成 embeddings）
voice = RealtimeVoiceAssistantRAG()

# 使用（自动应用置信度门控）
response = voice.chat_with_rag("How do I measure DC voltage?")
```

### 2. 直接使用 RAGRetriever

```python
from voice.rag_retriever import RAGRetriever

# 初始化
retriever = RAGRetriever(api_key="your_api_key")

# 检索
result = retriever.retrieve("What is the maximum current?")

if result["status"] == "success":
    # 高置信度，使用检索到的内容
    chunks = result["chunks"]
    scores = result["scores"]
    context = retriever.get_context_for_llm(chunks)
    # ... 调用 LLM with context
elif result["status"] == "no_answer":
    # 低置信度，fail-fast
    message = result["message"]
    # 直接返回给用户，不调用 LLM
```

## 测试

运行测试脚本验证置信度门控：

```bash
cd /home/dogu/robot_workspace/DOOOGU
python3 voice/test_rag_gating.py
```

测试脚本会：
1. 测试高置信度查询（应该 PASS）
2. 测试低置信度查询（应该 FAIL-FAST）
3. 显示每个查询的 top-1 score
4. 给出测试总结和调优建议

## 日志示例

### 高置信度（PASS）

```
✅ [RAG Retrieve] PASS: High confidence
   Query: How do I measure DC voltage with a multimeter?
   Top-1 Score: 0.856 >= Threshold: 0.350
   Retrieved chunks:
      1. [0.856] dmm.md (chunk 0)
      2. [0.782] dmm.md (chunk 1)
      3. [0.645] power_supply.md (chunk 0)
```

### 低置信度（FAIL-FAST）

```
🚫 [RAG Retrieve] FAIL-FAST: Confidence too low
   Query: How do I use MATLAB?
   Top-1 Score: 0.215 < Threshold: 0.350
   Top chunks:
      1. [0.215] oscope.md (chunk 2)
      2. [0.198] signal_gen.md (chunk 1)
      3. [0.167] dmm.md (chunk 3)
```

## 调优建议

### 阈值太高（太多 FAIL-FAST）

- **症状**：合法的实验室问题被拒绝
- **解决**：降低 `RAG_CONFIDENCE_THRESHOLD`（例如从 0.35 降到 0.30）

### 阈值太低（仍有幻觉）

- **症状**：不相关的问题仍然生成答案
- **解决**：提高 `RAG_CONFIDENCE_THRESHOLD`（例如从 0.35 升到 0.40）

### 找到最佳阈值

1. 运行 `test_rag_gating.py`
2. 查看每个测试用例的 top-1 score
3. 在"应该 pass 的最低分"和"应该 fail 的最高分"之间选择阈值

**示例**：
- 合法问题最低分：0.65
- 无关问题最高分：0.28
- 推荐阈值：0.35（在两者之间，留有安全边际）

## 工作流程

```
User Query
    ↓
[1. Embed Query]
    ↓
[2. Retrieve Top-K Chunks]
    ↓
[3. Confidence Gating]
    ├─→ Top-1 Score < THRESHOLD
    │       ↓
    │   [FAIL-FAST] 
    │       ↓
    │   Return: "I can't find this in the knowledge base"
    │   (不调用 LLM)
    │
    └─→ Top-1 Score >= THRESHOLD
            ↓
        [PASS]
            ↓
        Format Context from Top-K Chunks
            ↓
        Call LLM with Retrieved Context + RAG Contract
            ↓
        Return LLM Response
```

## API 响应格式

### 成功（高置信度）

```python
{
    "status": "success",
    "chunks": [
        {"text": "...", "source": "dmm.md", "chunk_id": 0},
        {"text": "...", "source": "dmm.md", "chunk_id": 1}
    ],
    "scores": [0.856, 0.782, 0.645],
    "metadata": {
        "query": "How do I measure DC voltage?",
        "top1_score": 0.856,
        "decision": "pass",
        "timestamp": 1234567890.123
    }
}
```

### 失败（低置信度）

```python
{
    "status": "no_answer",
    "message": "I can't find this in the lab knowledge base. Please rephrase or ask a different question.",
    "metadata": {
        "query": "How do I use MATLAB?",
        "top1_score": 0.215,
        "decision": "fail_fast",
        "reason": "low_confidence",
        "timestamp": 1234567890.123
    }
}
```

## 环境变量

可以通过环境变量覆盖配置：

```bash
export RAG_CONFIDENCE_THRESHOLD=0.40
export RAG_TOP_K=5
export RAG_VERBOSE_LOGGING=false
python3 robot_ui.py
```

## 兼容性说明

### Realtime API

由于 Realtime API 需要在会话开始时提供完整的 instructions，无法在每个 turn 动态检索，因此：

- `chat_with_rag()` **使用置信度门控**（✅ 完全实现）
- `_realtime_session()` **使用全文档上下文**（⚠️ 无门控，保持原有行为）

如果需要在 Realtime API 中实现门控，需要：
1. 在每个 turn 接收到用户输入后手动检索
2. 通过 `conversation.item.create` 动态注入上下文
3. 这需要更复杂的实现，可以后续添加

## 故障排查

### 问题：所有查询都被 fail-fast

**可能原因**：
1. Embeddings 未生成
2. API key 无效
3. 阈值设置过高

**解决**：
```bash
# 检查日志
python3 voice/test_rag_gating.py

# 查看 embeddings 是否生成
# 应该看到：✅ [RAG] Generated embeddings in X.XXs (shape: (N, 1536))
```

### 问题：合法问题被拒绝

**解决**：降低阈值
```python
# voice/rag_config.py
RAG_CONFIDENCE_THRESHOLD = 0.30  # 从 0.35 降到 0.30
```

### 问题：仍有幻觉

**解决**：
1. 提高阈值
2. 加强 RAG Contract（编辑 `RAG_SYSTEM_INSTRUCTIONS`）
3. 检查文档内容是否有误导性信息

## 下一步优化建议

1. **混合检索**：结合 BM25（关键词）+ embedding（语义）
2. **重排序**：使用 cross-encoder 对初步检索结果重排序
3. **查询扩展**：生成多个查询变体提高召回率
4. **上下文压缩**：使用 LLM 压缩检索到的上下文
5. **反馈学习**：收集用户反馈优化检索质量

## 作者与版本

- **实现日期**：2026-02-04
- **版本**：1.0
- **适用场景**：实验室设备知识库问答
