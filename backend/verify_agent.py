import asyncio
import os
from agent_runner import process_query

# This script forces the agent to run one specific command
# so we can see if the API Key works.

async def main():
    print("--- 🔍 STARTING DIAGNOSTIC TEST ---")
    
    # 1. Print where we are looking for keys
    print(f"📂 Current Working Directory: {os.getcwd()}")
    
    # 2. explicit check before running agent
    key = os.getenv("OPENAI_API_KEY")
    if key:
        print(f"✅ API Key detected: {key[:8]}... (hidden)")
    else:
        print("❌ API Key NOT detected in environment variables yet.")

    # 3. Run the Agent
    print("\n💬 Sending test message to Nexus...")
    try:
        response = await process_query("Hello Nexus! Are you online and connected?")
        print("\n--- 🤖 AGENT RESPONSE ---")
        print(response)
        print("-------------------------")
        print("✅ SUCCESS: Agent is running.")
    except Exception as e:
        print(f"\n❌ FAILURE: Agent crashed.\nError: {e}")

if __name__ == "__main__":
    asyncio.run(main())