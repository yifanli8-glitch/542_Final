# RAG 测试问题

这些问题的答案**只能**在你的 TechRAG 文档中找到。如果 RAG 工作正常，AI 应该能够回答这些问题。

## 测试问题列表

### 简单问题（测试基本 RAG 功能）

1. **"How do I measure DC voltage with a multimeter?"**
   - 期望答案：应该提到将探头插入正确的插孔，旋转旋钮到 DC 电压设置等

2. **"What socket should I plug the red probe into for measuring voltage?"**
   - 期望答案：Far right socket（最右边的插孔）

3. **"How do I calibrate oscilloscope probes?"**
   - 期望答案：应该提到连接到校准信号、调整等

### 中等难度问题（测试具体细节）

4. **"What is the maximum current the A socket on the multimeter can measure?"**
   - 期望答案：10 Amps

5. **"What load mode should I set on the signal generator when using BNC to BNC cables?"**
   - 期望答案：High Z

6. **"What frequency and amplitude should I set for the ramp waveform in test case W0?"**
   - 期望答案：100 kHz, 2.5 V peak-to-peak

### 高级问题（测试理解和综合）

7. **"Why might the voltage on my oscilloscope be twice as large as expected?"**
   - 期望答案：应该提到 load setting 不匹配的问题

8. **"What are the four types of equipment covered in the lab skills documents?"**
   - 期望答案：Power Supply, Multimeter (DMM), Signal Generator, Oscilloscope

## 如果没有 RAG 会怎样？

如果 RAG **没有**工作，AI 会：
- 给出通用的答案（而不是文档中的具体步骤）
- 不知道具体的值（如 10 Amps, High Z 等）
- 无法回答文档特有的问题（如 test case W0）

## 测试方法

1. 运行 `python3 test_integration.py`
2. 说 "iroi" 唤醒
3. 问上面的任意一个问题
4. 检查 AI 的回答是否包含文档中的具体信息

如果 AI 给出了准确的、文档中的信息 → RAG 工作正常 ✅
如果 AI 给出通用答案或说不知道 → RAG 没有工作 ❌
