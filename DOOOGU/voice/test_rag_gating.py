#!/usr/bin/env python3
"""
Test RAG Confidence Gating
Verifies that the retrieval system correctly gates based on confidence scores
"""
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voice.rag_retriever import RAGRetriever
from voice.rag_config import RAG_CONFIDENCE_THRESHOLD

def test_rag_gating():
    """Test RAG retrieval with various queries"""
    
    print("=" * 80)
    print("RAG CONFIDENCE GATING TEST")
    print("=" * 80)
    print(f"\nThreshold: {RAG_CONFIDENCE_THRESHOLD}")
    print(f"Expected behavior:")
    print(f"  - High confidence (>= {RAG_CONFIDENCE_THRESHOLD}): Pass to LLM")
    print(f"  - Low confidence (< {RAG_CONFIDENCE_THRESHOLD}): Fail-fast\n")
    
    # Initialize retriever
    print("Initializing RAG retriever...")
    retriever = RAGRetriever()
    print()
    
    # Test queries from test_rag_questions.md
    test_cases = [
        # Should PASS (high confidence - questions from docs)
        {
            "query": "How do I measure DC voltage with a multimeter?",
            "expected": "pass",
            "description": "Direct question from DMM docs"
        },
        {
            "query": "What socket should I plug the red probe into for measuring voltage?",
            "expected": "pass",
            "description": "Specific detail from DMM docs"
        },
        {
            "query": "What is the maximum current the A socket on the multimeter can measure?",
            "expected": "pass",
            "description": "Specific value (10 Amps) from DMM docs"
        },
        {
            "query": "What load mode should I set on the signal generator when using BNC to BNC cables?",
            "expected": "pass",
            "description": "Specific setting (High Z) from signal_gen docs"
        },
        
        # Should FAIL-FAST (low confidence - not in docs)
        {
            "query": "How do I use MATLAB for signal processing?",
            "expected": "fail",
            "description": "Not in knowledge base (MATLAB)"
        },
        {
            "query": "What is the weather today?",
            "expected": "fail",
            "description": "Completely unrelated question"
        },
        {
            "query": "Tell me a joke",
            "expected": "fail",
            "description": "Not a lab equipment question"
        },
        {
            "query": "How do I bake a cake?",
            "expected": "fail",
            "description": "Completely off-topic"
        },
    ]
    
    print("=" * 80)
    print("RUNNING TEST CASES")
    print("=" * 80)
    print()
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        query = test_case["query"]
        expected = test_case["expected"]
        description = test_case["description"]
        
        print(f"\n{'=' * 80}")
        print(f"TEST CASE {i}/{len(test_cases)}")
        print(f"Query: {query}")
        print(f"Description: {description}")
        print(f"Expected: {expected.upper()}")
        print("-" * 80)
        
        # Retrieve
        result = retriever.retrieve(query)
        
        # Check result
        actual_status = result["status"]
        actual_decision = result["metadata"].get("decision", "unknown")
        
        if actual_status == "success":
            actual = "pass"
        elif actual_status == "no_answer":
            actual = "fail"
        else:
            actual = "error"
        
        # Verify
        if actual == expected:
            status = "✅ PASS"
            passed += 1
        else:
            status = "❌ FAIL"
            failed += 1
        
        print(f"\nResult: {status}")
        print(f"  Actual: {actual.upper()} (decision: {actual_decision})")
        
        # Print metadata
        if "top1_score" in result["metadata"]:
            print(f"  Top-1 Score: {result['metadata']['top1_score']:.4f}")
        
        if "top_chunks" in result["metadata"]:
            print(f"  Top Chunks:")
            for j, chunk_info in enumerate(result["metadata"]["top_chunks"][:3], 1):
                print(f"    {j}. [{chunk_info['score']:.4f}] {chunk_info['source']} (chunk {chunk_info['chunk_id']})")
    
    # Summary
    print(f"\n{'=' * 80}")
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Total: {len(test_cases)}")
    print(f"Passed: {passed} ✅")
    print(f"Failed: {failed} ❌")
    print(f"Success Rate: {passed / len(test_cases) * 100:.1f}%")
    print()
    
    if failed == 0:
        print("🎉 All tests passed! RAG confidence gating is working correctly.")
    else:
        print("⚠️ Some tests failed. You may need to adjust RAG_CONFIDENCE_THRESHOLD.")
        print(f"   Current threshold: {RAG_CONFIDENCE_THRESHOLD}")
        print(f"   Suggestion: Review the scores above and adjust accordingly.")
    
    return passed, failed


if __name__ == "__main__":
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not set")
        print("   Please set it in your environment or config.py")
        sys.exit(1)
    
    try:
        passed, failed = test_rag_gating()
        sys.exit(0 if failed == 0 else 1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
