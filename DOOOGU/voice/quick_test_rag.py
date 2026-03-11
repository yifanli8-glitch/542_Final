#!/usr/bin/env python3
"""
Quick RAG Test - Simple interactive test for RAG confidence gating
"""
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    print("=" * 80)
    print("QUICK RAG CONFIDENCE GATING TEST")
    print("=" * 80)
    print()
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        # Try loading from config
        try:
            from config import OPENAI_API_KEY as config_key
            if config_key and "在这里填入你的API Key" not in config_key:
                api_key = config_key
                os.environ["OPENAI_API_KEY"] = api_key
        except:
            pass
    
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not set")
        print("   Please set it in your environment or config.py")
        sys.exit(1)
    
    # Initialize retriever
    print("Initializing RAG retriever...")
    from voice.rag_retriever import RAGRetriever
    from voice.rag_config import RAG_CONFIDENCE_THRESHOLD
    
    retriever = RAGRetriever()
    print()
    print(f"Confidence threshold: {RAG_CONFIDENCE_THRESHOLD}")
    print()
    
    # Test queries
    test_queries = [
        "How do I measure DC voltage with a multimeter?",
        "What is the maximum current the A socket can measure?",
        "How do I use MATLAB?",  # Should fail-fast
    ]
    
    print("Testing queries:")
    print("-" * 80)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Query: {query}")
        result = retriever.retrieve(query)
        
        if result["status"] == "success":
            print(f"   ✅ PASS (top-1 score: {result['metadata']['top1_score']:.3f})")
            print(f"   Retrieved from: {result['chunks'][0]['source']}")
        elif result["status"] == "no_answer":
            print(f"   🚫 FAIL-FAST (top-1 score: {result['metadata']['top1_score']:.3f})")
            print(f"   Message: {result['message']}")
    
    print()
    print("-" * 80)
    print("\n✅ Quick test complete!")
    print("\nFor full testing, run: python3 voice/test_rag_gating.py")
    print("For documentation, see: voice/RAG_GATING_README.md")
    print()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
