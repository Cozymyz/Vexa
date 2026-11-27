"""
build_corpus.py
Construct per-project analysis corpora for LLM review.
Input:
  - project/<project_name>/   (source code, fixed commits)
  - 02_script_output/<project_name>.json  (optional, from AST script)
  - 01_manual_review/<project_name>.md    (optional, from manual review)
Output:
  - llm_analysis/corpus/<project_name>/corpus.json
"""

import os
import sys
import json
import glob
import re
import csv

# ==================== CONFIGURATION ====================
PROJECT_ROOT = "project"               # folder containing all project directories
SCRIPT_OUTPUT_DIR = "02_script_output" # optional AST results
MANUAL_REVIEW_DIR = "01_manual_review" # optional manual review notes
CORPUS_OUTPUT_DIR = "llm_analysis/corpus"

MAX_STORE_FILE_CHARS = 8000   # truncate store file content
MAX_COMPONENT_CHARS = 5000    # truncate component samples (lowered to fit more files)
MAX_COMP_SAMPLE_RATIO = 0.5   # sample at most 50% of total Vuex components
MAX_COMP_SAMPLE_ABSOLUTE = 60 # absolute upper bound
MIN_COMP_SAMPLE = 10          # always sample at least this many

IGNORE_DIRS = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor"}

# Known store directory patterns (in priority order)
STORE_CANDIDATES = [
    "src/store",
    "store",
    "src/vuex",
    "vuex",
    "resources/js/store",
    "resources/assets/js/store",
    "client/store",
    "app/store",
]

# Vuex interaction patterns
VUEX_PATTERNS = {
    "mapState": r'mapState\s*\(',
    "mapGetters": r'mapGetters\s*\(',
    "mapMutations": r'mapMutations\s*\(',
    "mapActions": r'mapActions\s*\(',
    "dollar_store_state": r'\$store\.state',
    "dollar_store_getters": r'\$store\.getters',
    "dollar_store_commit": r'\$store\.commit\s*\(',
    "dollar_store_dispatch": r'\$store\.dispatch\s*\(',
}

# ==================== HELPER FUNCTIONS ====================

def safe_read(filepath, limit=None):
    """Read file safely, return empty string on error, optionally truncate."""
    if not os.path.isfile(filepath):
        return ""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception:
        return ""
    if limit and len(content) > limit:
        content = content[:limit] + "\n... [TRUNCATED] ..."
    return content

def generate_tree(path, max_depth=3, prefix=""):
    """
    Generate a directory tree string using pure Python (no external command).
    Returns a string similar to the Unix 'tree' command output.
    """
    if not os.path.isdir(path):
        return ""
    lines = []
    entries = sorted([e for e in os.listdir(path) if e not in IGNORE_DIRS])
    for i, entry in enumerate(entries):
        full = os.path.join(path, entry)
        connector = "└── " if i == len(entries) - 1 else "├── "
        lines.append(prefix + connector + entry)
        if os.path.isdir(full) and max_depth > 1:
            extension = "    " if i == len(entries) - 1 else "│   "
            subtree = generate_tree(full, max_depth - 1, prefix + extension)
            if subtree:
                lines.append(subtree)
    return "\n".join(lines)

def find_store_dir(project_path):
    """Find the store directory using known candidates or fallback to scanning."""
    for cand in STORE_CANDIDATES:
        full = os.path.join(project_path, cand)
        if os.path.isdir(full):
            return full
    # Fallback: search for any directory named 'store', 'vuex', 'stores' up to depth 3
    for root, dirs, _ in os.walk(project_path):
        if any(ign in root for ign in IGNORE_DIRS):
            continue
        depth = root.replace(project_path, "").count(os.sep)
        if depth > 3:
            continue
        for d in dirs:
            if d in ("store", "vuex", "stores"):
                return os.path.join(root, d)
    return None

def collect_vuex_components_and_stats(project_path):
    """
    Walk through all .vue files, count Vuex interaction patterns globally,
    and return (stats_dict, sampled_file_paths).
    stats_dict: {pattern_name: count}
    sampled_file_paths: list of file paths (relative to project_path) chosen for detailed review.
    """
    stats = {k: 0 for k in VUEX_PATTERNS}
    vuex_files = []  # files that contain any Vuex pattern

    for root, dirs, files in os.walk(project_path):
        # Skip ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for f in files:
            if not f.endswith(".vue"):
                continue
            fp = os.path.join(root, f)
            content = safe_read(fp)
            if not content:
                continue
            found = False
            for pat_name, pat_regex in VUEX_PATTERNS.items():
                matches = re.findall(pat_regex, content)
                if matches:
                    stats[pat_name] += len(matches)
                    found = True
            if found:
                # Store relative path for later sampling
                rel = os.path.relpath(fp, project_path)
                vuex_files.append((fp, rel))

    # Determine sample size
    total = len(vuex_files)
    sample_size = int(total * MAX_COMP_SAMPLE_RATIO)
    sample_size = max(MIN_COMP_SAMPLE, min(sample_size, MAX_COMP_SAMPLE_ABSOLUTE, total))
    # Take first sample_size (sorted for reproducibility)
    sampled = [rel for _, rel in sorted(vuex_files)[:sample_size]]
    return stats, sampled

# ==================== MAIN BUILDER ====================

def build_corpus_for_project(project_name):
    """Build corpus dict for a single project."""
    proj_dir = os.path.join(PROJECT_ROOT, project_name)
    if not os.path.isdir(proj_dir):
        print(f"[SKIP] Project directory not found: {proj_dir}")
        return None

    corpus = {
        "project": project_name,
        "tree": "",
        "store_dir": "",
        "store_files": {},
        "component_interaction_stats": {},
        "sampled_components": {},
        "script_metrics": None,
        "manual_review": "",
    }

    # 1. Directory tree (src/ preferred, otherwise whole project)
    src_path = os.path.join(proj_dir, "src")
    target = src_path if os.path.isdir(src_path) else proj_dir
    corpus["tree"] = generate_tree(target, max_depth=3)

    # 2. Find store directory
    store_dir = find_store_dir(proj_dir)
    if store_dir:
        corpus["store_dir"] = os.path.relpath(store_dir, proj_dir)
        # Collect store files (js/ts/vue)
        store_files = glob.glob(os.path.join(store_dir, "**/*"), recursive=True)
        store_files = [f for f in store_files if os.path.isfile(f) and f.endswith((".js", ".ts", ".vue"))]
        for sf in store_files:
            rel = os.path.relpath(sf, proj_dir)
            corpus["store_files"][rel] = safe_read(sf, MAX_STORE_FILE_CHARS)
    else:
        print(f"[WARN] No store directory found for {project_name}")

    # 3. Component interaction statistics and sampling
    stats, sampled_rel_paths = collect_vuex_components_and_stats(proj_dir)
    corpus["component_interaction_stats"] = stats
    # Read the sampled component files
    for rel in sampled_rel_paths:
        full_path = os.path.join(proj_dir, rel)
        corpus["sampled_components"][rel] = safe_read(full_path, MAX_COMPONENT_CHARS)

    # 4. Attach script output if exists
    script_path = os.path.join(SCRIPT_OUTPUT_DIR, f"{project_name}.json")
    if os.path.isfile(script_path):
        try:
            with open(script_path, "r") as f:
                corpus["script_metrics"] = json.load(f)
        except Exception as e:
            print(f"[WARN] Failed to load script output for {project_name}: {e}")

    # 5. Attach manual review if exists
    manual_path = os.path.join(MANUAL_REVIEW_DIR, f"{project_name}.md")
    if os.path.isfile(manual_path):
        corpus["manual_review"] = safe_read(manual_path)

    return corpus

def main():
    # Ensure output directory
    os.makedirs(CORPUS_OUTPUT_DIR, exist_ok=True)

    # Discover projects: either from final_sample.csv or all subdirs in PROJECT_ROOT
    csv_path = "final_sample.csv"
    if os.path.isfile(csv_path):
        with open(csv_path, newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)  # skip header
            projects = [row[0].strip() for row in reader if row and row[0].strip()]
    else:
        # Fallback: list all directories in PROJECT_ROOT
        projects = [d for d in os.listdir(PROJECT_ROOT)
                    if os.path.isdir(os.path.join(PROJECT_ROOT, d))]

    print(f"Found {len(projects)} projects to process.")

    for proj in projects:
        print(f"\nProcessing: {proj}")
        corpus = build_corpus_for_project(proj)
        if corpus is None:
            continue

        out_dir = os.path.join(CORPUS_OUTPUT_DIR, proj)
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "corpus.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(corpus, f, indent=2, ensure_ascii=False)
        print(f"  -> Saved {out_path}")

    print("\nDone. Corpora are ready in:", CORPUS_OUTPUT_DIR)

# Execute directly (no if __name__ guard)
main()