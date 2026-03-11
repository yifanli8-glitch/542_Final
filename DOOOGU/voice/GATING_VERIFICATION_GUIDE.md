# Gating Verification Guide

## How to Prove LLM is NOT Called When Confidence is Low

The code has been instrumented with explicit log markers to prove whether the LLM is being called.

## 🔍 Log Markers to Look For

### Gate Decision Markers

**🚫🚫🚫 [GATE BLOCKED]** - Confidence too low, LLM will NOT be called
```
================================================================================
🚫🚫🚫 [GATE BLOCKED] FAIL-FAST: Confidence too low
================================================================================
   Query: How do I use MATLAB?
   Top-1 Score: 0.215 < Threshold: 0.350
   Decision: BLOCK LLM CALL
   ⚠️  LLM WILL NOT BE CALLED - returning fail-fast message
================================================================================
```

**✅✅✅ [GATE PASSED]** - High confidence, LLM will be called
```
================================================================================
✅✅✅ [GATE PASSED] High confidence - LLM will be called
================================================================================
   Query: How do I measure DC voltage?
   Top-1 Score: 0.856 >= Threshold: 0.350
   Decision: ALLOW LLM CALL
   ✅ LLM WILL BE CALLED with retrieved context
================================================================================
```

### LLM Call Markers

**🤖🤖🤖 [LLM ENTRY POINT]** - LLM API is actually being called NOW
```
================================================================================
🤖🤖🤖 [LLM ENTRY POINT] Calling OpenAI API
================================================================================
   Model: gpt-4o
   ⚠️  LLM API CALL HAPPENING NOW
================================================================================
```

**✅ [LLM RESPONSE]** - LLM API call completed
```
================================================================================
✅ [LLM RESPONSE] OpenAI API call completed
================================================================================
   Response length: 245 chars
================================================================================
```

## 🧪 Verification Tests

### Test 1: Simple Proof (Recommended First)

```bash
cd /home/dogu/robot_workspace/DOOOGU
python3 voice/prove_gating_works.py
```

Tests ONE low-confidence query ("How do I use MATLAB?")

**Expected output:**
- ✅ You SHOULD see: `🚫🚫🚫 [GATE BLOCKED]`
- ✅ You SHOULD see: Response = "I can't find this in the lab knowledge base"
- ❌ You should NOT see: `🤖🤖🤖 [LLM ENTRY POINT]`

**This proves LLM is NOT called when confidence is low.**

### Test 2: Full Proof Test

```bash
python3 voice/test_llm_gating_proof.py
```

Tests 4 queries (2 should be blocked, 2 should pass)

**Expected pattern:**

For BLOCKED queries (MATLAB, weather):
- ✅ See: `🚫🚫🚫 [GATE BLOCKED]`
- ❌ NOT see: `🤖🤖🤖 [LLM ENTRY POINT]`

For PASSED queries (multimeter, current):
- ✅ See: `✅✅✅ [GATE PASSED]`
- ✅ See: `🤖🤖🤖 [LLM ENTRY POINT]`

### Test 3: Comprehensive Gating Test

```bash
python3 voice/test_rag_gating.py
```

Tests 8 queries with detailed similarity scores.

## 📊 How to Read the Logs

### Example 1: Blocked Query (LLM NOT Called)

```
================================================================================
📊 [RAG Chat] Starting retrieval with confidence gating
================================================================================

================================================================================
🚫🚫🚫 [GATE BLOCKED] FAIL-FAST: Confidence too low
================================================================================
   Query: How do I use MATLAB?
   Top-1 Score: 0.215 < Threshold: 0.350
   Decision: BLOCK LLM CALL
   Top chunks:
      1. [0.215] oscope.md (chunk 2)
      2. [0.198] signal_gen.md (chunk 1)
   ⚠️  LLM WILL NOT BE CALLED - returning fail-fast message
================================================================================

================================================================================
🚫🚫🚫 [RAG Chat] GATING BLOCKED - Returning without LLM call
================================================================================
   Status: no_answer
   Reason: Low retrieval confidence
   Message: I can't find this in the lab knowledge base...
   ⚠️  EXITING - LLM NOT CALLED
================================================================================

Final Response: I can't find this in the lab knowledge base. Please rephrase...
```

**Key observations:**
- 🚫🚫🚫 appears TWICE (once in retriever, once in chat)
- NO 🤖🤖🤖 marker = LLM was NOT called
- Response is the fail-fast message
- ✅ **PROOF: Gating works - LLM not called**

### Example 2: Passed Query (LLM Called)

```
================================================================================
📊 [RAG Chat] Starting retrieval with confidence gating
================================================================================

================================================================================
✅✅✅ [GATE PASSED] High confidence - LLM will be called
================================================================================
   Query: How do I measure DC voltage with a multimeter?
   Top-1 Score: 0.856 >= Threshold: 0.350
   Decision: ALLOW LLM CALL
   Retrieved chunks:
      1. [0.856] dmm.md (chunk 0)
      2. [0.782] dmm.md (chunk 1)
   ✅ LLM WILL BE CALLED with retrieved context
================================================================================

================================================================================
📝 [RAG Chat] Preparing LLM context
================================================================================
   ✅ Path: HIGH CONFIDENCE - Using retrieved chunks
   Chunks: 2
   Context length: 1234 chars
================================================================================

================================================================================
🤖🤖🤖 [LLM ENTRY POINT] Calling OpenAI API
================================================================================
   Model: gpt-4o
   ⚠️  LLM API CALL HAPPENING NOW
================================================================================

================================================================================
✅ [LLM RESPONSE] OpenAI API call completed
================================================================================
   Response length: 245 chars
================================================================================

Final Response: To measure DC voltage with a multimeter, first plug the red...
```

**Key observations:**
- ✅✅✅ appears (gate passed)
- 🤖🤖🤖 appears (LLM entry point)
- ✅ appears (LLM response)
- Response contains actual answer
- ✅ **PROOF: High confidence query calls LLM**

## 🎯 What to Check

### ✅ Gating is Working If:

1. **Low confidence queries:**
   - Show `🚫🚫🚫 [GATE BLOCKED]`
   - Do NOT show `🤖🤖🤖 [LLM ENTRY POINT]`
   - Return fail-fast message

2. **High confidence queries:**
   - Show `✅✅✅ [GATE PASSED]`
   - Show `🤖🤖🤖 [LLM ENTRY POINT]`
   - Return actual answer

### ❌ Gating is NOT Working If:

1. **Low confidence queries show `🤖🤖🤖 [LLM ENTRY POINT]`**
   - This means LLM is being called despite low confidence
   - Check the gating logic in `rag_retriever.py`

2. **All queries are blocked or all pass**
   - Threshold may be misconfigured
   - Check `RAG_CONFIDENCE_THRESHOLD` in `rag_config.py`

## 🔧 Debugging

### Enable Verbose Logging

Edit `voice/rag_config.py`:
```python
RAG_VERBOSE_LOGGING = True
```

### Adjust Threshold

Edit `voice/rag_config.py`:
```python
RAG_CONFIDENCE_THRESHOLD = 0.35  # Lower = more lenient, Higher = more strict
```

Or use environment variable:
```bash
export RAG_CONFIDENCE_THRESHOLD=0.40
python3 voice/prove_gating_works.py
```

### Check Specific Scores

Run the comprehensive test to see exact scores:
```bash
python3 voice/test_rag_gating.py
```

Look for the "Top-1 Score" in the output to understand where queries fall relative to the threshold.

## 📈 Expected Score Ranges

Based on the TechRAG documentation:

### Should PASS (score >= 0.35)
- "How do I measure DC voltage?" - ~0.85
- "What is the maximum current?" - ~0.80
- "How do I calibrate probes?" - ~0.75
- "What is High Z mode?" - ~0.70

### Should FAIL (score < 0.35)
- "How do I use MATLAB?" - ~0.21
- "What is the weather?" - ~0.15
- "Tell me a joke" - ~0.12
- "How do I bake a cake?" - ~0.10

## 🎬 Quick Verification Checklist

1. ✅ Run `python3 voice/prove_gating_works.py`
2. ✅ Look for `🚫🚫🚫 [GATE BLOCKED]`
3. ✅ Confirm NO `🤖🤖🤖 [LLM ENTRY POINT]`
4. ✅ Check response is fail-fast message
5. ✅ Done! Gating is working.

## 📞 If Something's Wrong

1. **Check API key**: `echo $OPENAI_API_KEY`
2. **Check files exist**: `ls -lh voice/rag_*.py`
3. **Check imports**: `python3 -c "from voice.rag_retriever import RAGRetriever; print('OK')"`
4. **Re-run with clean logs**: Clear terminal and run again
5. **Check for exceptions**: Look for `❌❌❌ [ERROR]` markers

---

**Summary**: The code is now instrumented with clear markers. If you see `🚫🚫🚫` without `🤖🤖🤖`, the gating is working and LLM is NOT being called for low-confidence queries.
