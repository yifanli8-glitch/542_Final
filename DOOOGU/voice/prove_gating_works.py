#!/usr/bin/env python3
"""
Simple proof that gating works - tests ONE low-confidence query
Watch the logs carefully for these markers:
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("\n" + "="*80)
print("SIMPLE GATING PROOF - Testing ONE low-confidence query")
print("="*80)
print("\nIf gating works correctly, you should see:")
print("  1. 🚫🚫🚫 [GATE BLOCKED] message")
print("  2. NO 🤖🤖🤖 [LLM ENTRY POINT] message")
print("  3. Response: 'I can't find this in the lab knowledge base'")
print("\n" + "="*80 + "\n")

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

# Initialize
print("Initializing voice assistant...")
from voice.realtime_voice_assistant_rag import RealtimeVoiceAssistantRAG

voice = RealtimeVoiceAssistantRAG()
print("\n" + "="*80)
print("Testing query: 'How do I use MATLAB?'")
print("This should have LOW confidence (not in docs)")
print("="*80 + "\n")

# Test
response = voice.chat_with_rag("How do I use MATLAB?")

print("\n" + "="*80)
print("FINAL RESPONSE:")
print("="*80)
print(response)
print("="*80 + "\n")

# Verify
if "can't find this in the lab knowledge base" in response.lower():
    print("✅ SUCCESS: Gating worked!")
    print("   - Response indicates fail-fast")
    print("   - Check logs above for 🚫🚫🚫 [GATE BLOCKED]")
    print("   - Should NOT see 🤖🤖🤖 [LLM ENTRY POINT]")
else:
    print("❌ FAILURE: Gating did NOT work!")
    print("   - LLM was called and generated a response")
    print("   - Check logs above for 🤖🤖🤖 [LLM ENTRY POINT]")

print()
