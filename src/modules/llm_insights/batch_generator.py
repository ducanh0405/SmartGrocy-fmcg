
import json
import logging
import os
from typing import Dict, Any
from pathlib import Path
from datetime import datetime
from src.modules.llm_insights.gemini_client import GeminiClient

logger = logging.getLogger(__name__)

def generate_daily_insights_batch(data_summary: Dict[str, Any], output_path: str = "data/daily_insights.json"):
    """
    Generate daily insights using LLM and cache to disk.
    Run this once per day (batch job).
    
    Args:
        data_summary: Dictionary containing verifiable numbers (revenue, risk_sku, etc.)
        output_path: Path to save the cached JSON
    """
    logger.info("🤖 Starting Batch AI Insight Generation...")
    
    client = GeminiClient()
    
    # 1. Anti-Hallucination Prompt Engineering
    # Explicitly prohibit inventing numbers and restrict advice scope.
    prompt = f"""
    ROLE: Supply Chain Analyst for SmartGrocy.
    
    DATA CONTEXT (STRICTLY FACTUAL):
    - Report Date: {datetime.now().strftime('%Y-%m-%d')}
    - Total Revenue Forecast: {data_summary.get('revenue', 'N/A')}
    - Top Risk SKU: {data_summary.get('risk_sku', 'N/A')}
    - Stockout Probability for Risk SKU: {data_summary.get('risk_prob', 0)}%
    - Total Orders Generated: {data_summary.get('total_orders', 0)}
    - Total Items Replenished: {data_summary.get('total_items', 0)}
    
    TASK: 
    Write a concise 3-sentence executive summary based ONLY on the data above.
    
    CONSTRAINTS:
    1. Do NOT invent new numbers.
    2. Do NOT recommend actions outside of restocking or pricing adjustments.
    3. If data is missing, state "Data unavailable".
    
    OUTPUT FORMAT:
    JSON with a single key "summary".
    Example: {{"summary": "Revenue is projected to be X. SKU Y is at high risk..."}}
    """
    
    try:
        # 2. Call LLM
        # Note: client.generate returns a string. We need to parse it or just store the text.
        # Ideally, we ask for JSON mode if supported, or strict formatting.
        # Here we just get the text and wrap it.
        
        response_text = client.generate(prompt)
        
        # Try to parse JSON if the model followed instructions perfectly, 
        # otherwise wrap the text.
        try:
            # Clean up potential markdown code blocks
            clean_text = response_text.replace("```json", "").replace("```", "").strip()
            insight_json = json.loads(clean_text)
        except json.JSONDecodeError:
            # Fallback if model returned plain text
            insight_json = {"summary": response_text}
            
        # Add metadata
        insight_json["generated_at"] = datetime.now().isoformat()
        insight_json["job_id"] = data_summary.get("job_id", "unknown")
        
        # 3. Cache to Disk
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(insight_json, f, indent=2)
            
        logger.info(f"✅ Insights cached successfully to {output_path}")
        return insight_json
        
    except Exception as e:
        logger.error(f"❌ Failed to generate batch insights: {e}")
        # Write error state to cache so dashboard knows something went wrong
        error_state = {
            "summary": "Insight generation failed. Please check system logs.",
            "error": str(e),
            "generated_at": datetime.now().isoformat()
        }
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(error_state, f, indent=2)
        return error_state
