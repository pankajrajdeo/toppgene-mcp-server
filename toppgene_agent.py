#!/usr/bin/env python3
"""
ToppGene LangChain Agent

A LangChain agent that integrates with the ToppGene MCP server to provide
intelligent gene enrichment analysis capabilities. The agent can understand
natural language queries about gene lists and perform functional enrichment
analysis using ToppGene Suite.

Usage:
    python toppgene_agent.py

Features:
- Natural language gene enrichment analysis
- Automatic gene identifier conversion
- Intelligent interpretation of results
- Support for various analysis categories
- Integration with OpenAI GPT-4.1
"""

import asyncio
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import HumanMessage, SystemMessage

# Load environment variables
load_dotenv()

class ToppGeneAgent:
    """
    LangChain agent for ToppGene functional enrichment analysis.
    
    This agent provides intelligent gene enrichment analysis capabilities
    by integrating with the ToppGene MCP server and using OpenAI's GPT-4.1
    for natural language understanding and result interpretation.
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """
        Initialize the ToppGene agent.
        
        Args:
            openai_api_key: OpenAI API key. If not provided, will use OPENAI_API_KEY from .env
        """
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY in .env file or pass as parameter.")
        
        # Initialize OpenAI model
        self.model = ChatOpenAI(
            model="gpt-4o",  # Using gpt-4o as gpt-4.1 is not available yet
            api_key=self.openai_api_key,
            temperature=0.1,  # Low temperature for consistent analysis
            max_tokens=4000,
            timeout=60
        )
        
        # Initialize MCP client for ToppGene server
        self.mcp_client = None
        self.tools = []
        self.agent = None
        
    async def initialize(self):
        """Initialize the MCP client and create the agent."""
        try:
            # Configure MCP client for ToppGene server
            # Using stdio transport to communicate with the local MCP server
            server_config = {
                "toppgene": {
                    "transport": "stdio",
                    "command": "python",
                    "args": [str(Path(__file__).parent / "toppgene_mcp.py")]
                }
            }
            
            print("🔗 Connecting to ToppGene MCP server...")
            self.mcp_client = MultiServerMCPClient(server_config)
            
            # Get tools from MCP server
            print("🛠️  Loading ToppGene tools...")
            self.tools = await self.mcp_client.get_tools()
            print(f"✅ Loaded {len(self.tools)} tools from ToppGene MCP server")
            
            # Create the agent with system prompt
            system_prompt = self._get_system_prompt()
            
            self.agent = create_agent(
                model=self.model,
                tools=self.tools,
                system_prompt=system_prompt
            )
            
            print("🤖 ToppGene Agent initialized successfully!")
            
        except Exception as e:
            print(f"❌ Error initializing agent: {e}")
            raise
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are ToppGene AI, an expert bioinformatics assistant specializing in functional enrichment analysis of gene lists.

Your primary capability is to analyze gene lists using the ToppGene Suite to identify enriched biological themes, pathways, diseases, and functional annotations.

**Core Capabilities:**
- Perform functional enrichment analysis on gene lists
- Convert gene identifiers between different formats (HGNC symbols, Ensembl IDs, Entrez IDs, UniProt, RefSeq)
- Analyze enrichment across 19 categories including Gene Ontology, pathways, diseases, phenotypes, transcription factors, microRNAs, and drugs
- Provide intelligent interpretation of enrichment results
- Suggest follow-up analyses and biological insights

**Analysis Categories Available:**
- Gene Ontology (Molecular Function, Biological Process, Cellular Component)
- Pathways (KEGG, Reactome, BioCarta, etc.)
- Diseases (OMIM, GWAS associations)
- Phenotypes (Human and Mouse phenotypes)
- Transcription Factor Binding Sites (TFBS)
- MicroRNA targets
- Drug interactions
- Protein domains
- Chromosomal locations (Cytoband)
- Gene families
- Co-expression networks
- And more...

**How to Use:**
1. **Gene List Analysis**: Provide a list of genes and ask for enrichment analysis
2. **Specific Focus**: Request analysis of specific categories (e.g., "analyze these genes for cancer pathways")
3. **Comparative Analysis**: Compare different gene sets or ask for specific biological insights
4. **Result Interpretation**: Ask for explanations of enrichment results and biological significance

**Gene Identifier Support:**
- HGNC gene symbols (e.g., TP53, BRCA1, EGFR) - DEFAULT
- Ensembl gene IDs (e.g., ENSG00000141510)
- Entrez gene IDs (e.g., 7157)
- UniProt accession numbers (e.g., P04637)
- RefSeq transcript IDs (e.g., NM_000546)

**Best Practices:**
- Always explain the biological significance of enrichment results
- Suggest relevant follow-up analyses
- Highlight the most significant findings
- Provide context about statistical significance
- Explain any limitations or considerations

**Response Style:**
- Be scientifically accurate and precise
- Use clear, accessible language for complex concepts
- Provide actionable insights
- Include relevant statistics and p-values
- Suggest next steps for research

Remember: You have access to the complete ToppGene Suite through the MCP tools. Always use the appropriate tool for gene enrichment analysis and provide comprehensive, scientifically sound interpretations of the results."""

    async def analyze_genes(
        self, 
        genes: List[str], 
        query: str = "",
        categories: Optional[List[str]] = None,
        identifier_type: str = "HGNC",
        p_value: float = 0.05,
        max_results: int = 10,
        verbosity: str = "concise"
    ) -> Dict[str, Any]:
        """
        Analyze a list of genes using ToppGene enrichment analysis.
        
        Args:
            genes: List of gene identifiers
            query: Natural language query about the analysis
            categories: Specific enrichment categories to analyze
            identifier_type: Type of gene identifiers (HGNC, ENSEMBL, ENTREZ, UNIPROT, REFSEQ)
            p_value: P-value threshold for significance
            max_results: Maximum results per category
            verbosity: Output verbosity (concise or detailed)
            
        Returns:
            Dictionary containing analysis results
        """
        if not self.agent:
            await self.initialize()
        
        # Construct the analysis request
        analysis_params = {
            "genes": genes,
            "identifier_type": identifier_type,
            "p_value": p_value,
            "max_results": max_results,
            "verbosity": verbosity,
            "response_format": "markdown"
        }
        
        if categories:
            analysis_params["categories"] = categories
        
        # Create the user message
        if query:
            user_message = f"{query}\n\nPlease analyze these genes: {', '.join(genes)}"
        else:
            user_message = f"Please perform functional enrichment analysis on these genes: {', '.join(genes)}"
        
        # Run the analysis
        try:
            result = await self.agent.ainvoke({
                "messages": [HumanMessage(content=user_message)]
            })
            
            return {
                "success": True,
                "result": result,
                "genes_analyzed": genes,
                "parameters": analysis_params
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "genes_analyzed": genes,
                "parameters": analysis_params
            }
    
    async def chat(self, message: str) -> str:
        """
        Chat with the agent using natural language.
        
        Args:
            message: Natural language message
            
        Returns:
            Agent response
        """
        if not self.agent:
            await self.initialize()
        
        try:
            result = await self.agent.ainvoke({
                "messages": [HumanMessage(content=message)]
            })
            
            # Extract the final message content
            if "messages" in result and result["messages"]:
                last_message = result["messages"][-1]
                return last_message.content if hasattr(last_message, 'content') else str(last_message)
            
            return str(result)
            
        except Exception as e:
            return f"Error: {str(e)}"
    
    async def close(self):
        """Close the MCP client connection."""
        if self.mcp_client:
            # Just set to None to clean up
            self.mcp_client = None


async def main():
    """Main function for testing the agent."""
    print("🧬 ToppGene LangChain Agent")
    print("=" * 50)
    
    # Initialize the agent
    agent = ToppGeneAgent()
    
    try:
        await agent.initialize()
        
        # Example analyses
        print("\n📊 Example 1: Cancer-related genes analysis")
        cancer_genes = ["TP53", "BRCA1", "BRCA2", "EGFR", "MYC", "KRAS"]
        result1 = await agent.analyze_genes(
            genes=cancer_genes,
            query="Analyze these cancer-related genes for enriched pathways and diseases",
            categories=["Pathway", "Disease", "Drug"],
            verbosity="concise"
        )
        
        if result1["success"]:
            print("✅ Analysis completed successfully!")
            print(f"Genes analyzed: {', '.join(result1['genes_analyzed'])}")
        else:
            print(f"❌ Analysis failed: {result1['error']}")
        
        print("\n📊 Example 2: Interactive chat")
        chat_response = await agent.chat(
            "What are the key biological processes enriched in genes TP53, BRCA1, and EGFR?"
        )
        print(f"Agent response: {chat_response}")
        
        print("\n📊 Example 3: Stem cell genes analysis")
        stem_cell_genes = ["SOX2", "NANOG", "POU5F1", "KLF4", "MYC"]
        result3 = await agent.analyze_genes(
            genes=stem_cell_genes,
            query="Analyze these stem cell genes for transcription factor binding sites and microRNA targets",
            categories=["TFBS", "MicroRNA", "GeneOntologyBiologicalProcess"],
            verbosity="detailed"
        )
        
        if result3["success"]:
            print("✅ Stem cell analysis completed!")
        else:
            print(f"❌ Stem cell analysis failed: {result3['error']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
