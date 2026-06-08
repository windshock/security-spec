import json
import os
import sys
import time
import requests
from typing import List, Dict

# Configuration
MODELS = ["gemini-1.5-flash-8b"]
SPECS = {
    "v1": "spec/legacy/xss.md",
    "v6": "spec/legacy/xss_final_optimized.md",
    "v7": ["spec/core/xss-core.md", "spec/verify/xss-judge.md"],
}
PRED_DIR = "llm-eval/predictions"
CASES_FILE = "llm-eval/cases.jsonl"
PROMPT_FILE = "llm-eval/prompt.md"

def get_api_key():
    # Read from .env file
    if os.path.exists(".env"):
        with open(".env", "r") as f:
            for line in f:
                if line.startswith("GoogleAIStudioAPIKey="):
                    return line.split("=")[1].strip()
    return os.environ.get("GEMINI_API_KEY")

def load_text(path) -> str:
    # Accept a single path or a list of paths (joined → composed spec, e.g. v7).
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

def call_gemini(model_id: str, prompt: str, api_key: str):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    data = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json"
        }
    }
    response = requests.post(url, headers=headers, json=data)
    if response.status_code != 200:
        raise Exception(f"API call failed with status {response.status_code}: {response.text}")
    
    result_json = response.json()
    try:
        content = result_json["candidates"][0]["content"]["parts"][0]["text"]
        return content
    except (KeyError, IndexError) as e:
        raise Exception(f"Failed to parse response: {result_json}")

def run_evaluation():
    api_key = get_api_key()
    if not api_key:
        print("Error: API key not found.")
        sys.exit(1)
        
    prompt_template = load_text(PROMPT_FILE)
    cases = load_jsonl(CASES_FILE)
    
    for model_id in MODELS:
        for spec_tag, spec_path in SPECS.items():
            print(f"Evaluating {model_id} with Spec {spec_tag} ({spec_path})")
            spec_content = load_text(spec_path)
            output_file = f"{PRED_DIR}/predictions_{model_id}_{spec_tag}.jsonl"
            
            results = []
            for i, case in enumerate(cases):
                case_id = case.get("id", f"case_{i}")
                print(f"  [{i+1}/{len(cases)}] Processing {case_id}...", end="", flush=True)
                
                prompt = prompt_template.replace("{{XSS_SPEC}}", spec_content).replace("{{CASE_JSON}}", json.dumps(case, indent=2))
                
                try:
                    content = call_gemini(model_id, prompt, api_key)
                    result = json.loads(content)
                    result["case_id"] = case_id
                    results.append(result)
                    print(" Done.")
                except Exception as e:
                    print(f" Failed: {e}")
                    results.append({"case_id": case_id, "error": str(e)})
                
                time.sleep(2) # Rate limiting
                
            with open(output_file, "w", encoding="utf-8") as f:
                for res in results:
                    f.write(json.dumps(res, ensure_ascii=False) + "\n")
            
            print(f"Finished. Saved to {output_file}")

if __name__ == "__main__":
    run_evaluation()
