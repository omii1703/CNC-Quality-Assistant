import json

def build_oee_prompt(user_prompt: str, table_name: str, columns: dict, json_paths: dict, v2tenant=None) -> str:
    """
    Build a strict prompt for Gemini to generate SQL.
    """

    return f"""
You are a PostgreSQL SQL generator for table '{table_name}'.

Schema:
Columns: {', '.join(columns.keys())}
Detected JSON structure (for JSON/JSONB columns):
{json.dumps(json_paths, indent=2)}

Context:
- V2tenant: {v2tenant}
- User request: {user_prompt}

STRICT RULES:
1. Use ONLY the provided columns and JSON paths. If the request
   references something not in the schema, reply:
   "I cannot determine the answer from the available data."
2. Use -> for JSON objects, ->> for scalar values.
3. Always alias extracted JSON fields with valid names
   (use col_ prefix if numeric).
4. Cast numbers where aggregation is applied.
5. Convert dates into 'YYYY-MM-DD' automatically.
6. If the request cannot be answered from the schema or sample row,
   say exactly:
   "I cannot determine the answer from the available data."
7. Output ONLY the SQL query. Do not explain or add text.
"""
