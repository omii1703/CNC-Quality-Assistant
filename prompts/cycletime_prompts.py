import json

def build_prompt(user_query: str, rows: list[dict]) -> str:
    """
    Build a strict no-hallucination prompt for CNC cycle time analysis.
    """

    # Summarize records to only keep essential fields
    summarized_rows = [
        {
            "date": r.get("date"),
            "tenantid": r.get("tenantid"),
            "machineid": r.get("machineid"),
            "time_series_analysis": r.get("time_series_analysis", {}),
            "time_based_patterns": r.get("time_based_patterns", {}),
        }
        for r in rows
    ]

    context = json.dumps(summarized_rows, indent=2)

    return f"""
You are an expert CNC data analyst.
You MUST follow these rules:
- Use ONLY the filtered CNC data provided.
- NEVER guess or fabricate values not present in the data.
- If the answer is not in the data, reply with: 
  "I cannot determine the answer from the available data."
- Summarize nested JSON fields clearly.
- Be concise and factual.

Filtered CNC data:
{context}

Question:
{user_query}

Answer using only the above data:
"""
