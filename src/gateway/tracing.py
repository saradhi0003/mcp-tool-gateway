import json
import time
import uuid
from typing import Any, Dict, Optional
from .redaction import redact_data

class OTelJSONLTracer:
    """
    Simplified OTel-compatible JSONL tracer for evaluations.
    """
    def __init__(self, output_path: str = "traces.jsonl"):
        self.output_path = output_path

    def record_span(
        self, 
        name: str, 
        input_data: Any, 
        output_data: Any, 
        attributes: Optional[Dict[str, Any]] = None
    ):
        span = {
            "trace_id": str(uuid.uuid4()),
            "span_id": str(uuid.uuid4()),
            "timestamp": time.time(),
            "name": name,
            "input": redact_data(input_data),
            "output": redact_data(output_data),
            "attributes": attributes or {}
        }
        with open(self.output_path, "a") as f:
            f.write(json.dumps(span) + "\n")

    def export_eval(self, input_jsonl: str, output_jsonl: str):
        """
        Exports flagged/failed traces into golden eval fixture schema.
        """
        golden_cases = []
        with open(input_jsonl, "r") as f:
            for line in f:
                span = json.loads(line)
                # Logic: export if error or explicitly flagged (synthetic)
                if span.get("output", {}).get("is_error") or span.get("attributes", {}).get("flagged"):
                    golden_cases.append({
                        "input": span["input"],
                        "expected": span["output"],
                        "metadata": span["attributes"]
                    })
        
        with open(output_jsonl, "w") as f:
            for case in golden_cases:
                f.write(json.dumps(case) + "\n")
