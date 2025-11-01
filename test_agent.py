#!/usr/bin/env python3
"""
Simple test of ToppGene Agent with visible output
"""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.append(str(Path(__file__).parent))
from toppgene_agent import ToppGeneAgent

load_dotenv()

async def test_with_output():
    """Test the agent and show actual results."""
    print("🧬 ToppGene Agent Test with Output")
    print("=" * 60)
    
    agent = ToppGeneAgent()
    
    try:
        await agent.initialize()
        
        # Test 1: Simple query
        print("\n📊 Test 1: Analyzing cancer genes")
        print("-" * 60)
        response = await agent.chat(
            "Analyze these genes: TP53, BRCA1, EGFR, MYC. "
            "Show me the most enriched pathways and diseases."
        )
        print(f"\n🤖 Agent Response:\n{response}")
        
        print("\n" + "=" * 60)
        
        # Test 2: Direct analysis
        print("\n📊 Test 2: Direct gene enrichment analysis")
        print("-" * 60)
        genes = ["SOX2", "NANOG", "POU5F1"]
        print(f"Analyzing: {', '.join(genes)}")
        
        result = await agent.analyze_genes(
            genes=genes,
            query="What are the enriched biological processes?",
            categories=["GeneOntologyBiologicalProcess"],
            verbosity="concise"
        )
        
        if result["success"]:
            print("\n✅ Analysis completed!")
            # The result contains the full response from the agent
            if "messages" in result["result"]:
                last_message = result["result"]["messages"][-1]
                if hasattr(last_message, 'content'):
                    print(f"\n🤖 Results:\n{last_message.content}")
        else:
            print(f"❌ Failed: {result['error']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await agent.close()

if __name__ == "__main__":
    asyncio.run(test_with_output())

