#!/usr/bin/env python3
"""
ToppGene MCP Server

A Model Context Protocol server providing access to ToppGene Suite's functional enrichment 
analysis capabilities. This server enables gene list enrichment analysis across multiple 
annotation categories including Gene Ontology, pathways, phenotypes, and more.

The server automatically handles gene symbol conversion to Entrez IDs and supports all 
ToppGene enrichment categories with customizable statistical parameters.

Usage:
    python toppgene_mcp.py
"""

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List, Dict, Any
from enum import Enum
import httpx
import json
import csv
from pathlib import Path
from datetime import datetime

# Constants
CHARACTER_LIMIT = 25000
API_BASE_URL = "https://toppgene.cchmc.org/API"
DEFAULT_TIMEOUT = 60.0
TSV_OUTPUT_DIR = Path(__file__).parent / "outputs"

# Initialize MCP server
mcp = FastMCP("toppgene")


# Enums for input validation
class GeneIdentifierType(str, Enum):
    """Valid gene identifier types for input."""
    HGNC = "HGNC"
    ENSEMBL = "ENSEMBL"
    ENTREZ = "ENTREZ"
    UNIPROT = "UNIPROT"
    REFSEQ = "REFSEQ"


class EnrichmentCategory(str, Enum):
    """Valid enrichment analysis categories."""
    GENE_ONTOLOGY_MOLECULAR_FUNCTION = "GeneOntologyMolecularFunction"
    GENE_ONTOLOGY_BIOLOGICAL_PROCESS = "GeneOntologyBiologicalProcess"
    GENE_ONTOLOGY_CELLULAR_COMPONENT = "GeneOntologyCellularComponent"
    HUMAN_PHENO = "HumanPheno"
    MOUSE_PHENO = "MousePheno"
    DOMAIN = "Domain"
    PATHWAY = "Pathway"
    PUBMED = "Pubmed"
    INTERACTION = "Interaction"
    CYTOBAND = "Cytoband"
    TFBS = "TFBS"
    GENE_FAMILY = "GeneFamily"
    COEXPRESSION = "Coexpression"
    COEXPRESSION_ATLAS = "CoexpressionAtlas"
    TOPP_CELL = "ToppCell"
    COMPUTATIONAL = "Computational"
    MICRO_RNA = "MicroRNA"
    DRUG = "Drug"
    DISEASE = "Disease"


class CorrectionMethod(str, Enum):
    """Valid p-value correction methods."""
    NONE = "none"
    FDR = "FDR"
    BONFERRONI = "Bonferroni"


class ResponseFormat(str, Enum):
    """Output format for tool responses."""
    MARKDOWN = "markdown"
    JSON = "json"


class VerbosityLevel(str, Enum):
    """Verbosity level for responses."""
    CONCISE = "concise"
    DETAILED = "detailed"


# Pydantic Models
class ToppGeneEnrichmentInput(BaseModel):
    """Input model for ToppGene enrichment analysis."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    genes: List[str] = Field(
        ...,
        description=(
            "List of gene identifiers. Examples: ['TP53', 'BRCA1', 'EGFR'] for HGNC symbols, "
            "['1482', '4205', '2626'] for Entrez IDs, ['ENSG00000141510', 'ENSG00000012048'] for Ensembl IDs. "
            "Minimum 1 gene required (5-10+ recommended for meaningful statistical analysis)."
        ),
        min_length=1,
        max_length=1000
    )
    
    identifier_type: GeneIdentifierType = Field(
        default=GeneIdentifierType.HGNC,
        description=(
            "Type of gene identifiers provided:\n"
            "- HGNC (default): Official gene symbols (e.g., 'TP53', 'BRCA1')\n"
            "- ENSEMBL: Ensembl gene IDs (e.g., 'ENSG00000141510')\n"
            "- ENTREZ: NCBI Entrez gene IDs (e.g., '7157')\n"
            "- UNIPROT: UniProt accession numbers (e.g., 'P04637')\n"
            "- REFSEQ: RefSeq transcript IDs (e.g., 'NM_000546')"
        )
    )
    
    categories: Optional[List[EnrichmentCategory]] = Field(
        default=None,
        description=(
            "Specific enrichment categories to analyze. If not provided, all categories are analyzed. "
            "Common combinations:\n"
            "- Cancer research: ['Pathway', 'Disease', 'Drug']\n"
            "- Gene regulation: ['TFBS', 'MicroRNA', 'GeneOntologyBiologicalProcess']\n"
            "- Clinical relevance: ['Disease', 'HumanPheno', 'Drug']\n"
            "- Functional annotation: ['GeneOntologyMolecularFunction', 'GeneOntologyBiologicalProcess', 'Pathway']"
        ),
        max_length=19
    )
    
    p_value: float = Field(
        default=0.05,
        description=(
            "P-value threshold for significance. Common values:\n"
            "- 0.05 (default): Standard significance threshold\n"
            "- 0.01: More stringent, fewer false positives\n"
            "- 0.1: More permissive, exploratory analysis"
        ),
        gt=0,
        le=1.0
    )
    
    min_genes: int = Field(
        default=1,
        description="Minimum number of query genes required in a term to be reported (default: 1)",
        ge=1,
        le=100
    )
    
    max_genes: int = Field(
        default=1500,
        description="Maximum number of genes allowed in a term (filters out very broad terms, default: 1500)",
        ge=1,
        le=10000
    )
    
    max_results: int = Field(
        default=10,
        description=(
            "Maximum number of enriched terms to return per category. "
            "Use lower values (5-10) for concise summaries, higher values (20-50) for comprehensive analysis. "
            "Default: 10"
        ),
        ge=1,
        le=100
    )
    
    correction_method: CorrectionMethod = Field(
        default=CorrectionMethod.FDR,
        description=(
            "Multiple testing correction method:\n"
            "- FDR (default): False Discovery Rate (Benjamini-Hochberg), good balance\n"
            "- Bonferroni: Very conservative, use for strong evidence requirements\n"
            "- none: No correction, use cautiously for exploratory analysis"
        )
    )
    
    verbosity: VerbosityLevel = Field(
        default=VerbosityLevel.CONCISE,
        description=(
            "Output detail level:\n"
            "- concise (default): Key findings and top results, optimal for AI interpretation and explanation\n"
            "- detailed: Comprehensive results with all metadata, gene lists, and statistics"
        )
    )
    
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description=(
            "Output format:\n"
            "- markdown (default): Human-readable formatted text, best for presentation and AI interpretation\n"
            "- json: Machine-readable structured data, best for programmatic processing or downstream analysis"
        )
    )

    @field_validator('genes')
    @classmethod
    def validate_genes(cls, v: List[str]) -> List[str]:
        """Validate gene list is not empty and contains valid identifiers."""
        if not v:
            raise ValueError("Gene list cannot be empty")
        # Remove duplicates while preserving order
        seen = set()
        unique_genes = []
        for gene in v:
            if gene and gene not in seen:
                seen.add(gene)
                unique_genes.append(gene)
        if not unique_genes:
            raise ValueError("Gene list must contain at least one valid identifier")
        return unique_genes


# Helper Functions
async def convert_genes_to_entrez(
    genes: List[str],
    identifier_type: GeneIdentifierType
) -> Dict[str, Any]:
    """
    Convert gene identifiers to Entrez IDs using ToppGene lookup API.
    
    Args:
        genes: List of gene identifiers
        identifier_type: Type of identifiers provided
        
    Returns:
        Dict containing mapping of symbols to Entrez IDs and any missing genes
        
    Raises:
        Exception: If API request fails with details for troubleshooting
    """
    # If already Entrez IDs, validate and return
    if identifier_type == GeneIdentifierType.ENTREZ:
        try:
            entrez_ids = [int(gene) for gene in genes]
            return {
                "entrez_ids": entrez_ids,
                "successful": len(entrez_ids),
                "missing": [],
                "mapping": {gene: int(gene) for gene in genes}
            }
        except ValueError as e:
            raise ValueError(f"Invalid Entrez ID format: {str(e)}")
    
    # Convert other identifier types to Entrez IDs
    lookup_url = f"{API_BASE_URL}/lookup"
    headers = {"Content-Type": "application/json"}
    payload = {"Symbols": genes}
    
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        try:
            response = await client.post(lookup_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(
                f"ToppGene lookup API error (status {e.response.status_code}). "
                f"This may indicate:\n"
                f"- API service is temporarily unavailable\n"
                f"- Network connectivity issues\n"
                f"- Rate limiting (if making many requests)\n"
                f"Try again in a few moments or verify ToppGene service status at https://toppgene.cchmc.org/"
            )
        except httpx.RequestError as e:
            raise Exception(
                f"Network error contacting ToppGene API: {str(e)}\n"
                f"Please check your internet connection and firewall settings."
            )
    
    # Process lookup results
    mapping = {}
    entrez_ids = []
    
    if "Genes" in data:
        for gene_info in data["Genes"]:
            submitted = gene_info.get("Submitted")
            entrez_id = gene_info.get("Entrez")
            if entrez_id:
                mapping[submitted] = entrez_id
                entrez_ids.append(entrez_id)
    
    # Identify missing genes
    found_symbols = set(mapping.keys())
    missing = [g for g in genes if g not in found_symbols]
    
    return {
        "entrez_ids": entrez_ids,
        "successful": len(entrez_ids),
        "missing": missing,
        "mapping": mapping
    }


async def run_enrichment_analysis(
    entrez_ids: List[int],
    categories: Optional[List[EnrichmentCategory]],
    p_value: float,
    min_genes: int,
    max_genes: int,
    max_results: int,
    correction_method: CorrectionMethod
) -> Dict[str, Any]:
    """
    Run enrichment analysis via ToppGene API.
    
    Args:
        entrez_ids: List of Entrez gene IDs
        categories: List of enrichment categories to analyze
        p_value: P-value threshold
        min_genes: Minimum genes in term
        max_genes: Maximum genes in term
        max_results: Maximum results per category
        correction_method: Correction method
        
    Returns:
        Dict containing enrichment results
        
    Raises:
        Exception: If API request fails
    """
    enrich_url = f"{API_BASE_URL}/enrich"
    headers = {"Content-Type": "application/json"}
    
    # Build payload
    payload: Dict[str, Any] = {"Genes": entrez_ids}
    
    # Add categories if specified
    if categories:
        payload["Categories"] = [
            {
                "Type": cat.value,
                "PValue": p_value,
                "MinGenes": min_genes,
                "MaxGenes": max_genes,
                "MaxResults": max_results,
                "Correction": correction_method.value
            }
            for cat in categories
        ]
    
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        try:
            response = await client.post(enrich_url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(
                f"ToppGene enrichment API error (status {e.response.status_code}). "
                f"This may indicate invalid parameters or temporary service issues."
            )
        except httpx.RequestError as e:
            raise Exception(f"Network error during enrichment analysis: {str(e)}")


def generate_tsv_file(
    results: Dict[str, Any],
    conversion_info: Dict[str, Any],
    params: ToppGeneEnrichmentInput
) -> str:
    """
    Generate TSV file with enrichment results for subsequent analysis.
    
    Always generates a TSV file regardless of output format settings.
    This file can be used for code execution and further analysis.
    
    Args:
        results: Raw enrichment results from API
        conversion_info: Gene conversion information
        params: Original input parameters
        
    Returns:
        Path to generated TSV file
    """
    # Create output directory if needed
    TSV_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"toppgene_enrichment_{timestamp}.tsv"
    filepath = TSV_OUTPUT_DIR / filename
    
    annotations = results.get("Annotations", [])
    
    # Write TSV file
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter='\t')
        
        # Header
        writer.writerow([
            'Category',
            'Term_ID',
            'Term_Name',
            'PValue',
            'QValue_FDR',
            'QValue_Bonferroni',
            'Genes_In_Term',
            'Genes_In_Query',
            'Genes_Overlap',
            'Gene_Symbols'
        ])
        
        # Data rows
        for ann in annotations:
            gene_symbols = [g.get('Symbol', '') for g in ann.get('Genes', [])]
            
            writer.writerow([
                ann.get('Category', ''),
                ann.get('ID', ''),
                ann.get('Name', ''),
                ann.get('PValue', ''),
                ann.get('QValueFDRBH', ''),
                ann.get('QValueBonferroni', ''),
                ann.get('GenesInTerm', ''),
                ann.get('GenesInQuery', ''),
                ann.get('GenesInTermInQuery', ''),
                ','.join(gene_symbols)
            ])
    
    return str(filepath)


def format_enrichment_results_markdown_concise(
    results: Dict[str, Any],
    conversion_info: Dict[str, Any],
    params: ToppGeneEnrichmentInput
) -> str:
    """
    Format enrichment results as concise markdown for AI interpretation.
    
    Focuses on key findings and actionable insights, optimized for agents to explain to users.
    
    Args:
        results: Raw enrichment results from API
        conversion_info: Gene conversion information
        params: Original input parameters
        
    Returns:
        Concise markdown-formatted string
    """
    lines = []
    
    # Header
    lines.append("# ToppGene Enrichment Analysis")
    lines.append("")
    
    # Quick summary
    annotations = results.get("Annotations", [])
    input_genes = len(params.genes)
    converted = conversion_info['successful']
    
    lines.append(f"**Analyzed {converted} of {input_genes} genes** ")
    if conversion_info['missing']:
        missing_count = len(conversion_info['missing'])
        lines.append(f"({missing_count} genes could not be converted)")
    lines.append("")
    
    # Group results by category
    category_results: Dict[str, List[Dict]] = {}
    for ann in annotations:
        cat = ann.get("Category", "Unknown")
        if cat not in category_results:
            category_results[cat] = []
        category_results[cat].append(ann)
    
    if not category_results:
        lines.append("**No significant enrichments found.**")
        lines.append("")
        lines.append("**Suggestions to find enrichments:**")
        lines.append(f"- Increase p-value threshold (current: {params.p_value}) to 0.1 for exploratory analysis")
        lines.append(f"- Try correction_method='none' to see uncorrected results")
        lines.append(f"- Ensure genes are functionally related")
        lines.append(f"- Check that gene identifiers are correct")
        return "\n".join(lines)
    
    # Summary statistics
    total_enrichments = len(annotations)
    categories_count = len(category_results)
    lines.append(f"**Found {total_enrichments} significant enrichments across {categories_count} categories**")
    lines.append("")
    
    # Top findings (show only top 2-3 most significant terms per category)
    lines.append("## Key Findings")
    lines.append("")
    
    for category, terms in sorted(category_results.items(), key=lambda x: len(x[1]), reverse=True)[:5]:
        lines.append(f"### {category.replace('GeneOntology', 'GO ')}")
        
        # Show top 3 terms max for concise output
        for term in sorted(terms, key=lambda x: x.get('PValue', 1))[:3]:
            name = term.get('Name', 'Unknown')
            p_val = term.get('PValue', 0)
            q_val = term.get('QValueFDRBH', p_val)
            genes_in_term = term.get('GenesInTermInQuery', 0)
            genes_total = term.get('GenesInQuery', 0)
            
            # Format p-value
            if q_val < 0.001:
                p_str = f"{q_val:.2e}"
            else:
                p_str = f"{q_val:.4f}"
            
            lines.append(f"- **{name}** (p={p_str}, {genes_in_term}/{genes_total} genes)")
            
            # Show gene symbols for small overlaps
            if genes_in_term <= 5 and 'Genes' in term:
                gene_symbols = [g.get('Symbol', '') for g in term.get('Genes', [])]
                if gene_symbols:
                    lines.append(f"  - Genes: {', '.join(gene_symbols)}")
        
        lines.append("")
    
    # Add brief interpretation guidance
    lines.append("---")
    lines.append("")
    lines.append("**Interpretation Notes:**")
    lines.append(f"- P-values corrected using {params.correction_method.value} method")
    lines.append(f"- Lower p-values indicate stronger enrichment")
    if params.categories:
        lines.append(f"- Analysis limited to {len(params.categories)} selected categories")
    else:
        lines.append(f"- Showing top categories from comprehensive analysis of all 19 categories")
    
    result = "\n".join(lines)
    
    # Check character limit
    if len(result) > CHARACTER_LIMIT:
        # Truncate to half and add message
        lines_half = lines[:len(lines) // 2]
        lines_half.append("\n---")
        lines_half.append("\n**⚠️ Response Truncated**")
        lines_half.append(f"\nResults truncated for brevity. For complete results:")
        lines_half.append(f"- Use verbosity='detailed' parameter")
        lines_half.append(f"- Reduce max_results (current: {params.max_results})")
        lines_half.append(f"- Select specific categories instead of all")
        result = "\n".join(lines_half)
    
    return result


def format_enrichment_results_markdown_detailed(
    results: Dict[str, Any],
    conversion_info: Dict[str, Any],
    params: ToppGeneEnrichmentInput
) -> str:
    """
    Format enrichment results as detailed markdown with complete information.
    
    Args:
        results: Raw enrichment results from API
        conversion_info: Gene conversion information
        params: Original input parameters
        
    Returns:
        Detailed markdown-formatted string
    """
    lines = []
    
    # Header with full details
    lines.append("# ToppGene Enrichment Analysis - Detailed Results")
    lines.append("")
    
    # Gene Input Summary
    lines.append("## Gene Input Summary")
    lines.append(f"- **Input genes:** {len(params.genes)}")
    lines.append(f"- **Successfully converted:** {conversion_info['successful']}")
    lines.append(f"- **Identifier type:** {params.identifier_type.value}")
    if conversion_info['missing']:
        lines.append(f"- **Missing genes:** {', '.join(conversion_info['missing'][:10])}")
        if len(conversion_info['missing']) > 10:
            lines.append(f"  - ...and {len(conversion_info['missing']) - 10} more")
    lines.append("")
    
    # Analysis Parameters
    lines.append("## Analysis Parameters")
    lines.append(f"- **P-value threshold:** {params.p_value}")
    lines.append(f"- **Correction method:** {params.correction_method.value}")
    lines.append(f"- **Min genes in term:** {params.min_genes}")
    lines.append(f"- **Max genes in term:** {params.max_genes}")
    lines.append(f"- **Max results per category:** {params.max_results}")
    if params.categories:
        lines.append(f"- **Categories analyzed:** {', '.join([c.value for c in params.categories])}")
    else:
        lines.append(f"- **Categories analyzed:** All available (19 total)")
    lines.append("")
    
    # Enrichment Results
    annotations = results.get("Annotations", [])
    
    if not annotations:
        lines.append("## No Significant Enrichments Found")
        lines.append("")
        lines.append("**Possible reasons:**")
        lines.append("- P-value threshold is too stringent")
        lines.append("- Genes are not functionally related")
        lines.append("- Terms containing these genes don't meet min/max gene filters")
        lines.append("")
        lines.append("**Suggestions:**")
        lines.append(f"- Increase p_value from {params.p_value} to 0.1")
        lines.append(f"- Try correction_method='none'")
        lines.append(f"- Adjust min_genes or max_genes parameters")
        lines.append(f"- Verify gene identifiers are correct")
        return "\n".join(lines)
    
    # Group by category
    category_results: Dict[str, List[Dict]] = {}
    for ann in annotations:
        cat = ann.get("Category", "Unknown")
        if cat not in category_results:
            category_results[cat] = []
        category_results[cat].append(ann)
    
    total_enrichments = len(annotations)
    categories_count = len(category_results)
    
    lines.append(f"## Enrichment Results ({total_enrichments} total enrichments across {categories_count} categories)")
    lines.append("")
    
    # Show all categories with results
    for category, terms in sorted(category_results.items()):
        lines.append(f"### {category} ({len(terms)} enrichments)")
        lines.append("")
        
        # Sort by p-value
        for i, term in enumerate(sorted(terms, key=lambda x: x.get('PValue', 1)), 1):
            term_id = term.get('ID', '')
            name = term.get('Name', 'Unknown')
            p_val = term.get('PValue', 0)
            q_val_fdr = term.get('QValueFDRBH', p_val)
            q_val_bonf = term.get('QValueBonferroni', p_val)
            genes_in_term = term.get('GenesInTerm', 0)
            genes_in_query = term.get('GenesInQuery', 0)
            genes_overlap = term.get('GenesInTermInQuery', 0)
            
            lines.append(f"**{i}. {name}** ({term_id})")
            lines.append(f"   - **P-value:** {p_val:.2e}")
            lines.append(f"   - **FDR-corrected:** {q_val_fdr:.2e}")
            lines.append(f"   - **Bonferroni-corrected:** {q_val_bonf:.2e}")
            lines.append(f"   - **Gene overlap:** {genes_overlap}/{genes_in_query} query genes in term (term has {genes_in_term} total genes)")
            
            # Show all genes in the overlap
            if 'Genes' in term:
                gene_symbols = [g.get('Symbol', '') for g in term.get('Genes', [])]
                if gene_symbols:
                    lines.append(f"   - **Genes:** {', '.join(gene_symbols)}")
            
            lines.append("")
    
    result = "\n".join(lines)
    
    # Check character limit
    if len(result) > CHARACTER_LIMIT:
        # Truncate and add message
        lines_truncated = lines[:len(lines) // 2]
        lines_truncated.append("\n---")
        lines_truncated.append("\n**⚠️ Response Truncated**")
        lines_truncated.append(f"\nResults truncated from {total_enrichments} to approximately {total_enrichments // 2} enrichments.")
        lines_truncated.append(f"\n**To see more results:**")
        lines_truncated.append(f"- Reduce max_results (current: {params.max_results})")
        lines_truncated.append(f"- Select specific categories instead of all")
        lines_truncated.append(f"- Use JSON format and process programmatically")
        result = "\n".join(lines_truncated)
    
    return result


def format_enrichment_results_json(
    results: Dict[str, Any],
    conversion_info: Dict[str, Any],
    params: ToppGeneEnrichmentInput
) -> str:
    """
    Format enrichment results as structured JSON.
    
    Args:
        results: Raw enrichment results from API
        conversion_info: Gene conversion information
        params: Original input parameters
        
    Returns:
        JSON-formatted string
    """
    annotations = results.get("Annotations", [])
    
    # For concise JSON, limit fields
    if params.verbosity == VerbosityLevel.CONCISE:
        # Simplified annotations for concise mode
        simplified_annotations = []
        for ann in annotations:
            simplified_annotations.append({
                "category": ann.get("Category"),
                "id": ann.get("ID"),
                "name": ann.get("Name"),
                "p_value": ann.get("PValue"),
                "q_value_fdr": ann.get("QValueFDRBH"),
                "genes_overlap": ann.get("GenesInTermInQuery"),
                "genes_in_query": ann.get("GenesInQuery"),
                "gene_symbols": [g.get("Symbol") for g in ann.get("Genes", [])]
            })
        
        output = {
            "summary": {
                "input_genes": len(params.genes),
                "successfully_converted": conversion_info['successful'],
                "total_enrichments": len(annotations),
                "categories_with_results": len(set(a.get("Category") for a in annotations))
            },
            "parameters": {
                "identifier_type": params.identifier_type.value,
                "p_value_threshold": params.p_value,
                "correction_method": params.correction_method.value,
                "max_results_per_category": params.max_results
            },
            "enrichments": simplified_annotations
        }
    else:
        # Detailed JSON with all fields
        output = {
            "input_summary": {
                "input_genes": len(params.genes),
                "identifier_type": params.identifier_type.value,
                "successfully_converted": conversion_info['successful'],
                "missing_genes": conversion_info['missing']
            },
            "parameters": {
                "p_value_threshold": params.p_value,
                "correction_method": params.correction_method.value,
                "min_genes_in_term": params.min_genes,
                "max_genes_in_term": params.max_genes,
                "max_results_per_category": params.max_results,
                "categories_analyzed": [cat.value for cat in params.categories] if params.categories else "all"
            },
            "gene_mapping": conversion_info['mapping'] if params.identifier_type != GeneIdentifierType.ENTREZ else {},
            "enrichment_results": annotations,
            "total_enrichments": len(annotations),
            "categories_with_results": len(set(a.get("Category") for a in annotations))
        }
    
    result = json.dumps(output, indent=2)
    
    # Check character limit
    if len(result) > CHARACTER_LIMIT:
        annotations_list = output.get("enrichments", output.get("enrichment_results", []))
        truncated_count = max(1, len(annotations_list) // 2)
        
        if params.verbosity == VerbosityLevel.CONCISE:
            output["enrichments"] = annotations_list[:truncated_count]
        else:
            output["enrichment_results"] = annotations_list[:truncated_count]
        
        output["truncated"] = True
        output["truncation_message"] = (
            f"Response truncated from {len(annotations_list)} to {truncated_count} enrichments. "
            f"Try reducing max_results, selecting specific categories, or filtering results."
        )
        result = json.dumps(output, indent=2)
    
    return result


# MCP Tools
@mcp.tool(
    name="toppgene_enrichment_analysis",
    annotations={
        "title": "ToppGene Functional Enrichment Analysis",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def toppgene_enrichment_analysis(params: ToppGeneEnrichmentInput) -> str:
    """
    Perform functional enrichment analysis on a gene list using ToppGene Suite.
    
    This tool analyzes genes to identify enriched biological themes including Gene Ontology 
    terms, pathways, phenotypes, protein domains, transcription factor binding sites, 
    microRNA targets, drug interactions, and disease associations.
    
    IMPORTANT: This tool ALWAYS generates a TSV file with complete enrichment results,
    regardless of output format settings. This TSV file can be used for subsequent 
    code execution and analysis by the agent.
    
    The tool automatically converts gene identifiers (HGNC symbols, Ensembl IDs, UniProt, 
    RefSeq) to Entrez IDs before analysis, making it easy to work with any gene identifier format.
    
    **When to use this tool:**
    - Understand biological functions enriched in a gene set
    - Identify pathways or processes associated with genes
    - Find disease associations for a gene list
    - Discover transcription factors or microRNAs regulating genes
    - Analyze differentially expressed genes from experiments
    - Prioritize candidate genes based on functional similarity
    
    **Key Features:**
    - Analyzes across 19 annotation categories (GO, pathways, diseases, etc.)
    - Automatic gene ID conversion from any format
    - Statistical significance testing with multiple correction methods
    - Concise AI-friendly output by default for easy interpretation
    - Detailed output available when comprehensive analysis is needed
    
    Args:
        params (ToppGeneEnrichmentInput): Analysis parameters including:
            - genes (List[str], required): Gene identifiers, e.g., ['TP53', 'BRCA1', 'EGFR']
            - identifier_type (str, default='HGNC'): Type of identifiers (HGNC, ENSEMBL, ENTREZ, UNIPROT, REFSEQ)
            - categories (List[str], optional): Specific categories to analyze (default: all 19 categories)
            - p_value (float, default=0.05): Significance threshold
            - min_genes (int, default=1): Minimum genes required in term
            - max_genes (int, default=1500): Maximum genes in term (filters broad terms)
            - max_results (int, default=10): Top results per category
            - correction_method (str, default='FDR'): P-value correction (FDR, Bonferroni, none)
            - verbosity (str, default='concise'): Output level (concise for key findings, detailed for comprehensive)
            - response_format (str, default='markdown'): Output format (markdown or json)
    
    Returns:
        str: Enrichment analysis results in requested format.
        
        OUTPUT STRUCTURE:
        1. TSV file path (ALWAYS generated for code execution/analysis)
        2. Text output based on format and verbosity settings
        
        TSV FILE:
        - Contains all enrichment results in tab-separated format
        - Columns: Category, Term_ID, Term_Name, PValue, QValue_FDR, QValue_Bonferroni, 
                   Genes_In_Term, Genes_In_Query, Genes_Overlap, Gene_Symbols
        - Can be used with pandas, code execution, or other analysis tools
        
        TEXT OUTPUT (based on response_format and verbosity):
        
        **Concise markdown** (default): Key findings optimized for AI interpretation
        - Gene conversion summary
        - Top enriched terms per category (2-3 most significant)
        - Brief interpretation notes
        - Actionable insights
        
        **Detailed markdown**: Comprehensive results for thorough analysis
        - Complete gene conversion details
        - All analysis parameters
        - All enriched terms with full statistics
        - Complete gene lists
        
        **JSON format**: Structured data for programmatic processing
        - All enrichment statistics and metadata
        - Gene mapping information
        - Full or simplified schema based on verbosity
    
    **Common Usage Patterns:**
    
    ```python
    # Quick analysis for interpretation (default)
    toppgene_enrichment_analysis({
        "genes": ["TP53", "BRCA1", "EGFR", "MYC", "KRAS"]
    })
    
    # Focus on specific biology
    toppgene_enrichment_analysis({
        "genes": ["SOX2", "NANOG", "POU5F1", "KLF4"],
        "categories": ["TFBS", "MicroRNA", "GeneOntologyBiologicalProcess"]
    })
    
    # Clinical/disease focus
    toppgene_enrichment_analysis({
        "genes": ["CFTR", "BRCA1", "BRCA2", "DMD", "HTT"],
        "categories": ["Disease", "HumanPheno", "Drug"],
        "p_value": 0.01
    })
    
    # Comprehensive detailed analysis
    toppgene_enrichment_analysis({
        "genes": ["TP53", "BRCA1", "EGFR"],
        "verbosity": "detailed",
        "max_results": 20
    })
    
    # JSON for downstream processing
    toppgene_enrichment_analysis({
        "genes": ["ENSG00000141510", "ENSG00000012048"],
        "identifier_type": "ENSEMBL",
        "response_format": "json"
    })
    ```
    
    **Error Handling:**
    - If genes not found: Reports missing genes and continues with successful conversions
    - If no enrichments: Provides specific suggestions to adjust parameters
    - Network errors: Includes guidance on retrying and checking API status
    - Large results: Automatically truncates with filtering suggestions
    
    **Performance Notes:**
    - Typical analysis: 5-15 seconds
    - Large gene lists + all categories: 20-30 seconds
    - Results cached by ToppGene for repeated identical queries
    - Concise mode optimized for AI token efficiency (~500-2000 tokens)
    - Detailed mode for comprehensive analysis (~2000-10000 tokens)
    
    **Tips for Best Results:**
    - Use 5-10+ genes for meaningful statistical power
    - Start with concise output for quick insights, use detailed when needed
    - Select relevant categories to reduce noise and focus results
    - Adjust p_value based on exploratory vs confirmatory analysis
    - Use FDR correction (default) for good balance of sensitivity/specificity
    """
    try:
        # Step 1: Convert genes to Entrez IDs
        conversion_info = await convert_genes_to_entrez(
            params.genes,
            params.identifier_type
        )
        
        if not conversion_info['entrez_ids']:
            return (
                "**Error: Gene Conversion Failed**\n\n"
                f"None of the provided gene identifiers could be converted to Entrez IDs.\n"
                f"Missing genes: {', '.join(conversion_info['missing'][:20])}\n\n"
                "**Troubleshooting Steps:**\n"
                "1. Verify gene identifiers are spelled correctly (case-sensitive for symbols)\n"
                "2. Try a different identifier_type (e.g., ENSEMBL instead of HGNC)\n"
                "3. Check that genes are human genes (mouse orthologs may work)\n"
                "4. Visit https://toppgene.cchmc.org/check.jsp to validate gene symbols\n\n"
                "**Common Issues:**\n"
                "- Using outdated gene symbols (try current HGNC symbols)\n"
                "- Mixing identifier types (ensure all genes use same format)\n"
                "- Typos in gene names (double-check spelling)"
            )
        
        # Step 2: Run enrichment analysis
        results = await run_enrichment_analysis(
            conversion_info['entrez_ids'],
            params.categories,
            params.p_value,
            params.min_genes,
            params.max_genes,
            params.max_results,
            params.correction_method
        )
        
        # Step 3: ALWAYS generate TSV file for subsequent analysis
        tsv_path = generate_tsv_file(results, conversion_info, params)
        
        # Step 4: Format text results based on verbosity and format
        if params.response_format == ResponseFormat.JSON:
            text_output = format_enrichment_results_json(results, conversion_info, params)
        else:
            # Markdown format
            if params.verbosity == VerbosityLevel.CONCISE:
                text_output = format_enrichment_results_markdown_concise(results, conversion_info, params)
            else:
                text_output = format_enrichment_results_markdown_detailed(results, conversion_info, params)
        
        # Step 5: Prepend TSV file info to output
        tsv_info = (
            f"**TSV File Generated:** `{tsv_path}`\n"
            f"This file contains all enrichment results in tab-separated format for further analysis.\n\n"
            "---\n\n"
        )
        
        return tsv_info + text_output
    
    except Exception as e:
        error_msg = str(e)
        
        # Provide context-specific error guidance
        if "timeout" in error_msg.lower():
            suggestion = (
                "- The request timed out. This may indicate:\n"
                "  * ToppGene API is slow or overloaded\n"
                "  * Network connectivity issues\n"
                "  * Very large gene list (try with fewer genes)\n"
                "- Try again in a few moments\n"
                "- Consider reducing the number of genes or categories"
            )
        elif "status" in error_msg.lower() and "403" in error_msg:
            suggestion = (
                "- Access denied (403 error). This may indicate:\n"
                "  * IP-based rate limiting\n"
                "  * Temporary API restrictions\n"
                "- Wait a few minutes before retrying\n"
                "- Verify ToppGene service status at https://toppgene.cchmc.org/"
            )
        elif "network" in error_msg.lower():
            suggestion = (
                "- Check your internet connection\n"
                "- Verify firewall settings allow HTTPS to toppgene.cchmc.org\n"
                "- Try again in a few moments"
            )
        else:
            suggestion = (
                "- Verify gene identifiers are correct\n"
                "- Check that p_value is between 0 and 1\n"
                "- Ensure min_genes <= max_genes\n"
                "- Try with a smaller gene list if very large\n"
                "- If error persists, ToppGene API may be temporarily unavailable"
            )
        
        return (
            f"**Error during enrichment analysis:**\n\n"
            f"{error_msg}\n\n"
            f"**Troubleshooting:**\n{suggestion}"
        )


def main() -> None:
    """CLI entry point used by `python -m` and the project script."""
    mcp.run()


if __name__ == "__main__":
    main()
