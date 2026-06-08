import json
import os
import sys
import time
import requests
from typing import List, Dict

# Configuration
MODELS = ["gemma2:2b"]
# A spec value may be a single path or a list of paths joined at runtime.
# v7 is composed from the SSOT core + verify overlay (no on-disk duplication → no drift).
SPECS = {
    "v1": "spec/legacy/xss.md",
    "v6": "spec/legacy/xss_final_optimized.md",
    "v7": ["spec/core/xss-core.md", "spec/verify/xss-judge.md"],
}
PRED_DIR = "llm-eval/predictions"
CASES_FILE = "llm-eval/cases.jsonl"
PROMPT_FILE = "llm-eval/prompt.md"
OLLAMA_URL = "http://localhost:11434/api/generate"

def load_text(path) -> str:
    # Accept a single path or a list of paths (joined → composed spec).
    if isinstance(path, (list, tuple)):
        return "\n\n".join(load_text(p) for p in path)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def load_jsonl(path: str) -> List[Dict]:
    cases = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                cases.append(json.loads(line))
    return cases

def call_ollama(model_id: str, prompt: str):
    data = {
        "model": model_id,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    try:
        response = requests.post(OLLAMA_URL, json=data, timeout=60)
        if response.status_code != 200:
            raise Exception(f"Ollama call failed: {response.text}")
        return response.json().get("response", "")
    except Exception as e:
        raise Exception(f"Connection error to Ollama: {e}")

def run_evaluation():
    prompt_template = load_text(PROMPT_FILE)
    cases = load_jsonl(CASES_FILE)

    # Optional: restrict to specific spec tags, e.g. `python run_eval_local.py v7`
    only = set(sys.argv[1:])
    specs = {k: v for k, v in SPECS.items() if not only or k in only}

    for model_id in MODELS:
        for spec_tag, spec_path in specs.items():
            print(f"Evaluating LOCAL {model_id} with Spec {spec_tag} ({spec_path})")
            spec_content = load_text(spec_path)
            output_file = f"{PRED_DIR}/predictions_local_{model_id.replace(':', '_')}_{spec_tag}.jsonl"
            
            results = []
            for i, case in enumerate(cases):
                case_id = case.get("id", f"case_{i}")
                print(f"  [{i+1}/{len(cases)}] Processing {case_id}...", end="", flush=True)
                
                # Construct the prompt as specified in prompt.md
                prompt = prompt_template.replace("{{XSS_SPEC}}", spec_content).replace("{{CASE_JSON}}", json.dumps(case, indent=2))
                
                try:
                    content = call_ollama(model_id, prompt)
                    result = json.loads(content)
                    result["case_id"] = case_id
                    results.append(result)
                    print(" Done.")
                except Exception as e:
                    print(f" Failed: {e}")
                    results.append({"case_id": case_id, "error": str(e)})
                
            with open(output_file, "w", encoding="utf-8") as f:
                for res in results:
                    f.write(json.dumps(res, ensure_ascii=False) + "\n")
            
            print(f"Finished. Saved to {output_file}")

if __name__ == "__main__":
    run_evaluation()
