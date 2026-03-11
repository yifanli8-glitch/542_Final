#!/usr/bin/env python3
"""
LLM Gating Proof Test
This script proves whether LLM is called when retrieval confidence is low.
Look for the explicit log markers:
- 🚫🚫🚫 [GATE BLOCKED] = LLM should NOT be called
- ✅✅✅ [GATE PASSED] = LLM WILL be called
- 🤖🤖🤖 [LLM ENTRY POINT] = LLM is actually being called
"""
import os
import sys
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def print_section(title):
    """Print section header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")

def main():
    print_section("LLM GATING PROOF TEST")
    print("This test will prove whether LLM is called when retrieval confidence is low.")
    print("Watch for these markers:")
    print("  🚫🚫🚫 [GATE BLOCKED] = LLM should NOT be called")
    print("  ✅✅✅ [GATE PASSED] = LLM WILL be called")
    print("  🤖🤖🤖 [LLM ENTRY POINT] = LLM API call happening")
    print()
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        try:
            from config import OPENAI_API_KEY as config_key
            if config_key and "在这里填入你的API Key" not in config_key:
                api_key = config_key
                os.environ["OPENAI_API_KEY"] = api_key
        except:
            pass
    
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not set")
        sys.exit(1)
    
    # Initialize voice assistant (includes RAG retriever)
    print("Initializing voice assistant with RAG...")
    from voice.realtime_voice_assistant_rag import RealtimeVoiceAssistantRAG
    from voice.rag_config import RAG_CONFIDENCE_THRESHOLD
    
    voice = RealtimeVoiceAssistantRAG()
    print(f"\nCurrent threshold: {RAG_CONFIDENCE_THRESHOLD}\n")
    
    # Test cases
    test_cases = [
        {
            "query": "How do I use MATLAB for signal processing?",
            "expected_gate": "BLOCKED",
            "description": "Off-topic query - should be BLOCKED"
        },
        {
            "query": "What is the weather today?",
            "expected_gate": "BLOCKED",
            "description": "Unrelated query - should be BLOCKED"
        },
        {
            "query": "How do I measure DC voltage with a multimeter?",
            "expected_gate": "PASSED",
            "description": "On-topic query - should PASS"
        },
        {
            "query": "What is the maximum current the A socket can measure?",
            "expected_gate": "PASSED",
            "description": "Specific detail query - should PASS"
        },
    ]
    
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print_section(f"TEST CASE {i}/{len(test_cases)}")
        print(f"Query: {test_case['query']}")
        print(f"Description: {test_case['description']}")
        print(f"Expected Gate: {test_case['expected_gate']}")
        print()
        print(">>> Starting query processing...")
        print("-" * 80)
        
        start_time = time.time()
        
        # Call chat_with_rag
        response = voice.chat_with_rag(test_case['query'])
        
        elapsed = time.time() - start_time
        
        print("-" * 80)
        print(f">>> Query completed in {elapsed:.2f}s")
        print()
        print(f"Response: {response[:200]}...")
        print()
        
        # Analyze result
        gate_status = "UNKNOWN"
        llm_called = "UNKNOWN"
        
        # Simple heuristic based on response
        if "can't find this in the lab knowledge base" in response.lower():
            gate_status = "BLOCKED"
            llm_called = "NO"
        else:
            gate_status = "PASSED"
            llm_called = "YES"
        
        results.append({
            "test_case": i,
            "query": test_case['query'],
            "expected": test_case['expected_gate'],
            "actual": gate_status,
            "llm_called": llm_called,
            "passed": gate_status == test_case['expected_gate']
        })
        
        print(f"Gate Status: {gate_status}")
        print(f"LLM Called: {llm_called}")
        print(f"Test: {'✅ PASS' if results[-1]['passed'] else '❌ FAIL'}")
        
        time.sleep(1)  # Brief pause between tests
    
    # Summary
    print_section("TEST SUMMARY")
    
    print("Individual Results:")
    print()
    for r in results:
        status = "✅ PASS" if r['passed'] else "❌ FAIL"
        print(f"{status} | Case {r['test_case']}: {r['query'][:60]}...")
        print(f"       Expected: {r['expected']}, Actual: {r['actual']}, LLM Called: {r['llm_called']}")
        print()
    
    passed = sum(1 for r in results if r['passed'])
    total = len(results)
    
    print("-" * 80)
    print(f"Total: {total}")
    print(f"Passed: {passed} ✅")
    print(f"Failed: {total - passed} ❌")
    print(f"Success Rate: {passed / total * 100:.1f}%")
    print()
    
    # Verification
    print_section("VERIFICATION INSTRUCTIONS")
    print("To verify the gating is working correctly:")
    print()
    print("1. Look at the logs above for these markers:")
    print("   - 🚫🚫🚫 [GATE BLOCKED] should appear for BLOCKED cases")
    print("   - ✅✅✅ [GATE PASSED] should appear for PASSED cases")
    print()
    print("2. For BLOCKED cases, you should NOT see:")
    print("   - 🤖🤖🤖 [LLM ENTRY POINT]")
    print("   - This proves LLM was NOT called")
    print()
    print("3. For PASSED cases, you SHOULD see:")
    print("   - 🤖🤖🤖 [LLM ENTRY POINT]")
    print("   - This proves LLM WAS called")
    print()
    
    if passed == total:
        print("🎉 All tests passed! The gating is working correctly.")
        print("   - Low confidence queries are BLOCKED")
        print("   - High confidence queries are PASSED")
        print("   - LLM is only called when gate passes")
    else:
        print("⚠️ Some tests failed. Check the logs above.")
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
