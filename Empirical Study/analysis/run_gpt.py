#!/usr/bin/env python3
"""
run_gpt.py
Load project corpora, send to GPT (advanced model), save structured JSON outputs.
Requires: pip install openai python-dotenv
Environment variables: OPENAI_API_KEY, OPENAI_MODEL (default: gpt-4o)
"""

import os
import json
import glob
import time
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Constants
CORPUS_DIR = "llm_analysis/corpus"
OUTPUT_DIR = "llm_analysis/03_llm_output/gpt"
SYSTEM_PROMPT_PATH = "llm_analysis/prompts/reviewer_system.txt"
USER_PROMPT_TEMPLATE = """Analyze the following Vue.js project corpus and produce a JSON object conforming exactly to the schema below.

Project: {project_name} | Size: {size} | Domain: {domain}

Corpus includes:
- Directory tree (src/)
- Store directory files (truncated)
- Sampled Vuex-interacting components (up to 60 files)
- Global component interaction statistics (counts of mapHelpers vs $store calls)
- Script metrics (AST analysis) – may contain errors
- Manual review notes (if available)

Pay special attention to:
- Single-file stores: treat as one module but note if logical subgroups exist.
- Vue 3 + Vuex 4 syntax (createStore, setup functions).
- Dynamic module registration or conditional namespacing.

Required JSON schema:
{{
    "project": "{project_name}",
    "D1_modularity": {{
        "uses_modules_option": <boolean>,
        "total_module_like_files": <integer>,
        "namespaced_module_count": <integer>,
        "namespaced_ratio": <float>,
        "domain_oriented_module_count": <integer>,
        "ui_oriented_module_count": <integer>,
        "assessment": "HIGH" | "MEDIUM" | "LOW"
    }},
    "D2_mapping_clarity": {{
        "total_components_scanned": <integer>,
        "components_with_vuex_interaction": <integer>,
        "mapState_usage_count": <integer>,
        "mapGetters_usage_count": <integer>,
        "mapActions_usage_count": <integer>,
        "total_declarative_helper_usage": <integer>,
        "direct_store_access_count": <integer>,
        "declarative_vs_direct_ratio": <float>,
        "assessment": "HIGH" | "MEDIUM" | "LOW"
    }},
    "D3_structural_consistency": {{
        "logical_modules_identified": <integer>,
        "modules_with_complete_skeleton": <integer>,
        "skeleton_consistency_score": <float>,
        "module_details": [
            {{
                "module_name": "<string>",
                "files": ["<file_path>"],
                "state": <boolean>,
                "getters": <boolean>,
                "mutations": <boolean>,
                "actions": <boolean>,
                "complete_skeleton": <boolean>
            }}
        ],
        "separation_of_concerns_violations": [],
        "violation_count": 0,
        "assessment": "HIGH" | "MEDIUM" | "LOW"
    }}
}}

---

## Field Descriptions

### D1_modularity — Modularization Clarity
- `uses_modules_option`: Whether the store uses Vuex's `modules` option to split logic (true / false).
- `total_module_like_files`: Number of module-like files under the store directory (JS/TS files containing state/getters/mutations/actions).
- `namespaced_module_count`: Number of modules that have enabled `namespaced: true`.
- `namespaced_ratio`: Namespace coverage = `namespaced_module_count` / `total_module_like_files` (0.0 if denominator is 0).
- `domain_oriented_module_count`: Number of modules organized by business domain (not by UI page/view).
- `ui_oriented_module_count`: Number of modules organized by UI page/view.
- `assessment`: Assign "HIGH", "MEDIUM", or "LOW" according to the rules defined in the system prompt.

### D2_mapping_clarity — Component Mapping Clarity
- `total_components_scanned`: Total number of Vue components scanned (.vue files).
- `components_with_vuex_interaction`: Number of components that use Vuex at least once (via map helpers or $store).
- `mapState_usage_count`: Total occurrences of `mapState` across all components.
- `mapGetters_usage_count`: Total occurrences of `mapGetters` across all components.
- `mapActions_usage_count`: Total occurrences of `mapActions` across all components.
- `total_declarative_helper_usage`: Sum of `mapState` + `mapGetters` + `mapActions` (excluding `mapMutations` to align with script output).
- `direct_store_access_count`: Total occurrences of `this.$store.state`, `this.$store.getters`, `this.$store.dispatch`, `this.$store.commit` across all components.
- `declarative_vs_direct_ratio`: `total_declarative_helper_usage` / `direct_store_access_count` (0.0 if denominator is 0).
- `assessment`: Assign according to the rules defined in the system prompt.

### D3_structural_consistency — Structural Consistency
- `logical_modules_identified`: Number of logical modules identified (by file or directory grouping; one module may span multiple files).
- `modules_with_complete_skeleton`: Number of modules that have a complete skeleton (state + getters + mutations + actions all present).
- `skeleton_consistency_score`: `modules_with_complete_skeleton` / `logical_modules_identified`.
- `module_details`: Array of detailed information for each module.
  - `module_name`: Name of the module (inferred from file name or directory name).
  - `files`: List of file paths belonging to this module (relative to project root).
  - `state` / `getters` / `mutations` / `actions`: Boolean indicating whether the module defines that part.
  - `complete_skeleton`: True if all four parts are present.
- `separation_of_concerns_violations`: Fixed empty array `[]`.
- `violation_count`: Fixed integer `0`.
- `assessment`: Assign according to the rules defined in the system prompt.

---

**Important Notes**:
- Output **only pure JSON**. Do not include markdown code fences, comments, or any extra text.
- All numeric fields must be integers or floats, not strings.
- If a field cannot be determined due to insufficient information, make your best inference and fill it in; do not leave it blank or set it to null.
- Strictly adhere to the key names and nesting structure shown above. Do not add or remove fields.

Now analyze the corpus below and output only the JSON object.
**Important**: The sections labeled "SCRIPT METRICS" and "MANUAL REVIEW NOTES" are provided for additional context. Your analysis must be based primarily on the source code (directory tree, store files, sampled components). Do not directly copy assessment values from those sections; generate your own independent evaluation.

--- BEGIN CORPUS ---
{corpus_text}
--- END CORPUS ---
"""


def build_corpus_text(project_dir: str) -> str:
    """
    Convert the corpus.json for a project into a concise text block suitable for LLM input.
    """
    corpus_path = os.path.join(project_dir, "corpus.json")
    if not os.path.isfile(corpus_path):
        raise FileNotFoundError(f"No corpus.json found in {project_dir}")

    with open(corpus_path, "r", encoding="utf-8") as f:
        corpus = json.load(f)

    lines = []
    lines.append("=== DIRECTORY TREE ===")
    lines.append(corpus.get("tree", "(none)"))
    lines.append("")

    lines.append("=== STORE FILES ===")
    store_files = corpus.get("store_files", {})
    if store_files:
        for rel_path, content in store_files.items():
            lines.append(f"--- {rel_path} ---")
            lines.append(content)
    else:
        lines.append("(no store files found)")
    lines.append("")

    lines.append("=== COMPONENT INTERACTION STATS ===")
    stats = corpus.get("component_interaction_stats", {})
    if stats:
        lines.append(json.dumps(stats, indent=2))
    lines.append("")

    lines.append("=== SAMPLED COMPONENTS ===")
    sampled = corpus.get("sampled_components", {})
    if sampled:
        for rel_path, content in sampled.items():
            lines.append(f"--- {rel_path} ---")
            lines.append(content)
    else:
        lines.append("(no sampled components)")
    lines.append("")

    lines.append("=== SCRIPT METRICS (automated tool output - for reference only) ===")
    script = corpus.get("script_metrics")
    if script:
        # Truncate script metrics to avoid excessive length
        script_str = json.dumps(script, indent=2)
        if len(script_str) > 3000:
            script_str = script_str[:3000] + "\n... [TRUNCATED] ..."
        lines.append(script_str)
    else:
        lines.append("(not available)")
    lines.append("")

    lines.append("=== MANUAL REVIEW NOTES (human inspector notes - for reference only) ===")
    manual = corpus.get("manual_review", "")
    if manual:
        lines.append(manual[:2000])  # truncate
    else:
        lines.append("(not available)")

    return "\n".join(lines)


def main():
    # Initialize OpenAI client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set in .env")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1")  # advanced model name
    print(f"Using model: {model}")

    client = OpenAI(api_key=api_key)

    # Load system prompt
    with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
        system_prompt = f.read()

    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Process each project corpus
    project_dirs = sorted(glob.glob(os.path.join(CORPUS_DIR, "*")))
    for proj_dir in project_dirs:
        if not os.path.isdir(proj_dir):
            continue
        project_name = os.path.basename(proj_dir)
        print(f"Processing GPT: {project_name}")

        try:
            corpus_text = build_corpus_text(proj_dir)
        except FileNotFoundError as e:
            print(f"  Skipping: {e}")
            continue

        # Prepare user message
        user_message = USER_PROMPT_TEMPLATE.format(
            project_name=project_name,
            size="?",       # can be extracted from corpus if available
            domain="?",
            corpus_text=corpus_text
        )

        # Call GPT API with retry
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=model,
                    temperature=0,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    response_format={"type": "json_object"}
                )
                break
            except Exception as e:
                print(f"  Attempt {attempt+1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(5)
                else:
                    print(f"  Giving up on {project_name}")
                    response = None

        if response is None:
            continue

        # Extract response content
        result_content = response.choices[0].message.content

        # Save full response including metadata
        output_record = {
            "project": project_name,
            "model": model,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            } if response.usage else None,
            "raw_response": result_content
        }

        output_path = os.path.join(OUTPUT_DIR, f"{project_name}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output_record, f, indent=2, ensure_ascii=False)

        print(f"  Done. Tokens used: {response.usage.total_tokens if response.usage else '?'}")

    print("GPT analysis complete.")


if __name__ == "__main__":
    main()