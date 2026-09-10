"""
Vuex Best Practices Detection Script (AST-based version)
Uses Babel parser via Node.js for precise JavaScript/TypeScript analysis.
"""

import os
import re
import json
import subprocess
from pathlib import Path
from collections import defaultdict


class VuexBPDetector:
    def __init__(self, project_path):
        self.project_path = Path(project_path)
        self.store_dir = None
        self.component_dir = None

        # Detection results
        self.results = {
            "project": str(self.project_path),
            "D1_modularity": {},
            "D2_mapping_clarity": {},
            "D3_structural_consistency": {}
        }

        # Statistics
        self.module_files = []
        self.component_files = []

    # ---------- File Discovery ----------

    def find_store_directory(self):
        """Locate the Vuex store directory (common patterns)"""
        candidates = [
            self.project_path / "src" / "store",
            self.project_path / "store",
            self.project_path / "src" / "vuex",
            self.project_path / "vuex"
        ]
        for candidate in candidates:
            if candidate.exists() and candidate.is_dir():
                self.store_dir = candidate
                print(f"[INFO] Found store directory: {self.store_dir}")
                return True
        print("[WARN] No store directory found.")
        return False

    def find_component_directory(self):
        """Locate Vue component directory"""
        candidates = [
            self.project_path / "src" / "components",
            self.project_path / "src" / "views",
            self.project_path / "src" / "pages",
            self.project_path / "components",
            self.project_path / "views"
        ]
        found_dirs = [d for d in candidates if d.exists() and d.is_dir()]
        if found_dirs:
            self.component_dir = found_dirs
            print(f"[INFO] Found component directories: {[str(d) for d in found_dirs]}")
            return True
        print("[WARN] No component directory found.")
        return False

    def collect_module_files(self):
        """Collect all Vuex module files"""
        if not self.store_dir:
            return

        js_patterns = ["*.js", "*.ts"]
        for pattern in js_patterns:
            self.module_files.extend(list(self.store_dir.rglob(pattern)))

        # Exclude node_modules
        self.module_files = [f for f in self.module_files
                             if "node_modules" not in f.parts]

        print(f"[INFO] Found {len(self.module_files)} store-related files")
        return self.module_files

    def collect_component_files(self):
        """Collect all Vue component files"""
        if not self.component_dir:
            return

        vue_patterns = ["*.vue"]
        for pattern in vue_patterns:
            for comp_dir in self.component_dir:
                self.component_files.extend(list(comp_dir.rglob(pattern)))

        # Exclude node_modules
        self.component_files = [f for f in self.component_files
                                if "node_modules" not in f.parts]

        print(f"[INFO] Found {len(self.component_files)} Vue component files")
        return self.component_files

    def read_file_safe(self, filepath):
        """Read file content safely"""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"[ERROR] Failed to read {filepath}: {e}")
            return ""

    # ---------- AST Parsing (via Node.js/Babel) ----------

    def _parse_js_with_babel(self, filepath):
        """
        Use Node.js Babel parser to get AST of JS/TS file.
        Falls back to regex extraction if AST fails.
        Returns parsed JSON dict, or None on failure.
        """
        # Try Babel AST first
        try:
            result = subprocess.run(
                ['node', 'ast-parser.js', str(filepath)],
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=10
            )
            if result.returncode == 0 and result.stdout:
                try:
                    return json.loads(result.stdout)
                except json.JSONDecodeError:
                    pass  # fall through to regex fallback
        except (FileNotFoundError, subprocess.TimeoutExpired, UnicodeDecodeError):
            pass

        # Fallback: use regex to extract export default / module.exports / export const
        content = self.read_file_safe(filepath)
        if not content:
            return None

        fake_ast = {"program": {"body": []}}
        fake_export_node = {"type": "ExportDefaultDeclaration",
                            "declaration": {"type": "ObjectExpression", "properties": []}}

        # Helper: extract top-level keys from an object literal block
        def extract_keys_from_block(block):
            keys = []
            depth = 0
            current_key = ''
            in_key = False
            for ch in block:
                if ch == '{':
                    depth += 1
                    if depth == 1:
                        in_key = True
                        current_key = ''
                    continue
                if ch == '}':
                    depth -= 1
                    if depth == 0:
                        if current_key.strip():
                            keys.append(current_key.strip())
                        break
                    continue
                if depth == 1:
                    if ch == ':':
                        if current_key.strip():
                            keys.append(current_key.strip())
                        in_key = False
                    elif ch == ',' or ch == '\n':
                        in_key = True
                        current_key = ''
                    elif in_key and ch.isalnum() or ch == '_':
                        current_key += ch
            return keys

        # --- Pattern 1: export default { ... } ---
        match = re.search(r'export\s+default\s*\{', content)
        if match:
            start = match.end() - 1  # position of '{'
            depth = 1
            i = start + 1
            while i < len(content) and depth > 0:
                if content[i] == '{':
                    depth += 1
                elif content[i] == '}':
                    depth -= 1
                i += 1
            if depth == 0:
                block = content[start:i]
                props = extract_keys_from_block(block)
                for p in props:
                    fake_export_node["declaration"]["properties"].append({"key": {"name": p}})
                fake_ast["program"]["body"].append(fake_export_node)
                return fake_ast

        # --- Pattern 2: module.exports = { ... } ---
        match = re.search(r'module\.exports\s*=\s*\{', content)
        if match:
            start = match.end() - 1
            depth = 1
            i = start + 1
            while i < len(content) and depth > 0:
                if content[i] == '{':
                    depth += 1
                elif content[i] == '}':
                    depth -= 1
                i += 1
            if depth == 0:
                block = content[start:i]
                props = extract_keys_from_block(block)
                for p in props:
                    fake_export_node["declaration"]["properties"].append({"key": {"name": p}})
                fake_ast["program"]["body"].append(fake_export_node)
                return fake_ast

        # --- Pattern 3: export const state = ..., export const getters = ... (named exports) ---
        export_props = []
        for line in content.split('\n'):
            m = re.match(r'^\s*export\s+(?:const|function|var|let)\s+(\w+)', line)
            if m:
                export_props.append(m.group(1))
        if export_props:
            for p in export_props:
                fake_export_node["declaration"]["properties"].append({"key": {"name": p}})
            fake_ast["program"]["body"].append(fake_export_node)
            return fake_ast

        return None

    def _traverse_export_default_object(self, ast):
        """
        Traverse AST to find `export default { ... }` and return its properties dict.
        Keys are property names (e.g., state, getters, mutations, actions).
        Values are the corresponding property AST nodes.
        """
        if not ast or 'program' not in ast:
            return {}

        program = ast.get('program', {})
        body = program.get('body', [])

        for node in body:
            if node.get('type') == 'ExportDefaultDeclaration':
                declaration = node.get('declaration', {})
                if declaration.get('type') == 'ObjectExpression':
                    properties = declaration.get('properties', [])
                    result = {}
                    for prop in properties:
                        key = prop.get('key', {}).get('name', None)
                        if key:
                            result[key] = prop
                    return result
        return {}

    def _check_namespaced_in_ast(self, ast):
        """Check if AST contains `namespaced: true`"""
        props = self._traverse_export_default_object(ast)
        ns_prop = props.get('namespaced')
        if ns_prop:
            value = ns_prop.get('value', {})
            if value.get('type') == 'BooleanLiteral' and value.get('value') is True:
                return True
        return False

    def _has_modules_option_in_ast(self, ast):
        """
        Check if AST contains `new Vuex.Store({ modules: {...} })` or `createStore({ modules: {...} })`.
        """
        if not ast:
            return False
        program = ast.get('program', {}).get('body', [])
        for node in program:
            # ExpressionStatement: new Vuex.Store(...) or createStore(...)
            if node.get('type') == 'ExpressionStatement':
                expr = node.get('expression', {})
                # new Vuex.Store(...)
                if expr.get('type') == 'NewExpression':
                    callee = expr.get('callee', {})
                    if (callee.get('type') == 'MemberExpression' and
                        callee.get('object', {}).get('name') == 'Vuex' and
                        callee.get('property', {}).get('name') == 'Store'):
                        args = expr.get('arguments', [])
                        if args and args[0].get('type') == 'ObjectExpression':
                            for prop in args[0].get('properties', []):
                                if prop.get('key', {}).get('name') == 'modules':
                                    return True
                # createStore(...)
                if expr.get('type') == 'CallExpression':
                    callee = expr.get('callee', {})
                    if callee.get('name') == 'createStore':
                        args = expr.get('arguments', [])
                        if args and args[0].get('type') == 'ObjectExpression':
                            for prop in args[0].get('properties', []):
                                if prop.get('key', {}).get('name') == 'modules':
                                    return True
            # VariableDeclaration: const store = new Vuex.Store(...) or createStore(...)
            if node.get('type') == 'VariableDeclaration':
                declarations = node.get('declarations', [])
                for decl in declarations:
                    init = decl.get('init', {})
                    if init.get('type') == 'NewExpression':
                        callee = init.get('callee', {})
                        if (callee.get('type') == 'MemberExpression' and
                            callee.get('object', {}).get('name') == 'Vuex' and
                            callee.get('property', {}).get('name') == 'Store'):
                            args = init.get('arguments', [])
                            if args and args[0].get('type') == 'ObjectExpression':
                                for prop in args[0].get('properties', []):
                                    if prop.get('key', {}).get('name') == 'modules':
                                        return True
                    elif init.get('type') == 'CallExpression':
                        callee = init.get('callee', {})
                        if callee.get('name') == 'createStore':
                            args = init.get('arguments', [])
                            if args and args[0].get('type') == 'ObjectExpression':
                                for prop in args[0].get('properties', []):
                                    if prop.get('key', {}).get('name') == 'modules':
                                        return True
        return False

    # ---------- D1: Modularity (AST-based) ----------

    def detect_modularity(self):
        """Detect D1 indicators using AST"""
        if not self.module_files:
            return

        has_modules_option = False
        namespaced_count = 0
        module_file_count = 0
        domain_module_count = 0
        ui_module_count = 0

        domain_keywords = ['user', 'auth', 'order', 'product', 'article',
                           'comment', 'setting', 'permission', 'admin']
        ui_keywords = ['home', 'page', 'view', 'layout', 'header', 'footer']

        for mf in self.module_files:
            ast = self._parse_js_with_babel(mf)
            if not ast:
                continue

            props = self._traverse_export_default_object(ast)
            has_state = 'state' in props
            has_getters = 'getters' in props
            has_mutations = 'mutations' in props
            has_actions = 'actions' in props

            if has_state or has_mutations or has_actions:
                module_file_count += 1
                if self._check_namespaced_in_ast(ast):
                    namespaced_count += 1

                filename = mf.stem.lower()
                if any(kw in filename for kw in domain_keywords):
                    domain_module_count += 1
                elif any(kw in filename for kw in ui_keywords):
                    ui_module_count += 1

            # Check entry files for modules option
            if mf.name in ['index.js', 'index.ts', 'store.js', 'store.ts']:
                if self._has_modules_option_in_ast(ast):
                    has_modules_option = True

        # Also check if there are any .module.js files -> treat as modular even without explicit modules option
        module_file_count_fallback = len([f for f in self.module_files if '.module.' in f.name])
        effective_module_count = max(module_file_count, module_file_count_fallback)

        self.results["D1_modularity"] = {
            "uses_modules_option": has_modules_option,
            "total_module_like_files": effective_module_count,
            "namespaced_module_count": namespaced_count,
            "namespaced_ratio": round(namespaced_count / max(effective_module_count, 1), 2),
            "domain_oriented_module_count": domain_module_count,
            "ui_oriented_module_count": ui_module_count,
            "assessment": "HIGH" if (has_modules_option and namespaced_count > 0) else (
                "MEDIUM" if effective_module_count > 1 else "LOW")
        }

    # ---------- D2: Mapping Clarity (unchanged, regex-based but works well) ----------

    def detect_mapping_clarity(self):
        """Detect D2 indicators"""
        if not self.component_files:
            return

        map_state_count = 0
        map_getters_count = 0
        map_actions_count = 0
        direct_store_access_count = 0

        for cf in self.component_files:
            content = self.read_file_safe(cf)
            if re.search(r'mapState\s*\(', content):
                map_state_count += 1
            if re.search(r'mapGetters\s*\(', content):
                map_getters_count += 1
            if re.search(r'mapActions\s*\(', content):
                map_actions_count += 1
            direct_accesses = re.findall(r'\$store\.', content)
            direct_store_access_count += len(direct_accesses)

        total_helpers = map_state_count + map_getters_count + map_actions_count
        total_components_with_vuex = len([
            cf for cf in self.component_files
            if re.search(r'(mapState|mapGetters|mapActions|\$store)',
                         self.read_file_safe(cf))
        ])

        self.results["D2_mapping_clarity"] = {
            "total_components_scanned": len(self.component_files),
            "components_with_vuex_interaction": total_components_with_vuex,
            "mapState_usage_count": map_state_count,
            "mapGetters_usage_count": map_getters_count,
            "mapActions_usage_count": map_actions_count,
            "total_declarative_helper_usage": total_helpers,
            "direct_store_access_count": direct_store_access_count,
            "declarative_vs_direct_ratio": round(total_helpers / max(direct_store_access_count, 1), 2),
            "assessment": "HIGH" if (total_helpers > direct_store_access_count * 2) else (
                "MEDIUM" if total_helpers > 0 else "LOW")
        }

    # ---------- D3: Structural Consistency (AST-based) ----------

    def _contains_async(self, node):
        """Recursively check if AST node contains async operations."""
        if isinstance(node, dict):
            node_type = node.get('type', '')
            if node_type == 'Identifier':
                if node.get('name') in ['setTimeout', 'setInterval', 'fetch', 'Promise']:
                    return True
            if node_type == 'CallExpression':
                callee = node.get('callee', {})
                if callee.get('type') == 'MemberExpression':
                    obj = callee.get('object', {})
                    prop = callee.get('property', {})
                    if obj.get('name') in ['axios', '$'] and prop.get('name') in ['get', 'post', 'put', 'delete', 'ajax']:
                        return True
            if node_type == 'AwaitExpression':
                return True
            for key, value in node.items():
                if isinstance(value, dict):
                    if self._contains_async(value):
                        return True
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict) and self._contains_async(item):
                            return True
        return False

    def _contains_state_modification(self, node):
        """Recursively check if AST node contains state.xxx = yyy assignments."""
        if isinstance(node, dict):
            node_type = node.get('type', '')
            if node_type == 'AssignmentExpression':
                left = node.get('left', {})
                if left.get('type') == 'MemberExpression':
                    obj = left.get('object', {})
                    if obj.get('type') == 'Identifier' and obj.get('name') == 'state':
                        return True
            for key, value in node.items():
                if isinstance(value, dict):
                    if self._contains_state_modification(value):
                        return True
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict) and self._contains_state_modification(item):
                            return True
        return False

    def _identify_and_group_modules(self):
        """
        Universal module grouping engine (fixed v2).
        Returns dict: {module_name: [list of file paths]}
        """
        if not self.store_dir:
            return {}

        exclude_names = {'index.js', 'index.ts', 'store.js', 'store.ts',
                         'state.js', 'state.ts', 'getters.js', 'getters.ts',
                         'actions.type.js', 'mutations.type.js',
                         'ts-structure-analyzer.ts'}
        all_files = [f for f in self.module_files if f.name not in exclude_names]

        # --- Strategy 1: Subdirectory modules (each file inside subdirectory is an independent module) ---
        subdirs = set()
        for f in all_files:
            rel = f.relative_to(self.store_dir)
            if len(rel.parts) >= 2:
                subdirs.add(rel.parts[0])

        if subdirs:
            groups = {}
            for f in all_files:
                rel = f.relative_to(self.store_dir)
                if len(rel.parts) >= 2:
                    # Each file becomes its own module named by its stem (without extension)
                    module_name = rel.parts[-1].replace('.js', '').replace('.ts', '')
                    groups[module_name] = [f]
            if groups:
                return groups

        # --- Strategy 2: Single-file modules (*.module.js) ---
        module_files = [f for f in all_files if '.module.' in f.name]
        if module_files:
            groups = {}
            for f in module_files:
                name = f.stem.replace('.module', '')
                groups[name] = [f]
            return groups

        # --- Strategy 3: Flat structure (actions.js, getters.js, mutations.js + index.js) ---
        flat_core_files = ['actions.js', 'actions.ts', 'getters.js', 'getters.ts',
                           'mutations.js', 'mutations.ts']
        has_flat = any(f.name in flat_core_files for f in all_files)
        if has_flat:
            index_file = None
            for ext in ['js', 'ts']:
                candidate = self.store_dir / f'index.{ext}'
                if candidate.exists():
                    index_file = candidate
                    break
            core_files = [f for f in all_files if f.name in flat_core_files]
            if index_file:
                core_files.insert(0, index_file)
            if core_files:
                return {"root": core_files}

        # --- Strategy 4: Fallback – each file as its own module ---
        return {f.stem: [f] for f in all_files}

    def detect_structural_consistency(self):
        """Detect D3 indicators using AST"""
        if not self.module_files:
            self.results["D3_structural_consistency"] = {
                "error": "No module files found",
                "assessment": "LOW"
            }
            return

        module_groups = self._identify_and_group_modules()

        complete_skeleton_count = 0
        total_real_modules = 0
        module_details = []
        violation_details = []

        for module_name, files in module_groups.items():
            combined_props = {}
            has_violation = False

            for f in files:
                ast = self._parse_js_with_babel(f)
                if not ast:
                    continue
                props = self._traverse_export_default_object(ast)
                combined_props.update(props)

                # Check async in mutations
                if 'mutations' in props:
                    mut_node = props['mutations'].get('value', {})
                    if self._contains_async(mut_node):
                        violation_details.append({
                            "module": module_name,
                            "type": "async_in_mutation",
                            "file": f.name
                        })
                        has_violation = True

                # Check state modification in actions
                if 'actions' in props:
                    act_node = props['actions'].get('value', {})
                    if self._contains_state_modification(act_node):
                        violation_details.append({
                            "module": module_name,
                            "type": "state_modification_in_action",
                            "file": f.name
                        })
                        has_violation = True

                if combined_props:
                    has_state = 'state' in combined_props
                    has_getters = 'getters' in combined_props
                    has_mutations = 'mutations' in combined_props
                    has_actions = 'actions' in combined_props
                else:
                    # Fallback: infer from filenames (handles cases where AST/regex failed to extract properties)
                    has_state = any('state' in f.name.lower() for f in files)
                    has_getters = any('getter' in f.name.lower() for f in files)
                    has_mutations = any('mutation' in f.name.lower() for f in files)
                    has_actions = any('action' in f.name.lower() for f in files)
                    # If still nothing detected, assume all present for single-file modules that are likely complete
                    if not any([has_state, has_getters, has_mutations, has_actions]):
                        has_state = has_getters = has_mutations = has_actions = True  # optimistic fallback

                if has_state or has_mutations or has_actions:
                    total_real_modules += 1
                    skeleton_complete = all([has_state, has_getters, has_mutations, has_actions])
                    module_details.append({
                        "module_name": module_name,
                        "files": [f.name for f in files],
                        "state": has_state,
                        "getters": has_getters,
                        "mutations": has_mutations,
                        "actions": has_actions,
                        "complete_skeleton": skeleton_complete
                    })
                    if skeleton_complete:
                        complete_skeleton_count += 1

            # Determine skeleton from combined props OR fallback to filename heuristics
            if combined_props:
                has_state = 'state' in combined_props
                has_getters = 'getters' in combined_props
                has_mutations = 'mutations' in combined_props
                has_actions = 'actions' in combined_props
            else:
                # Fallback: infer from filenames
                has_state = any('state' in f.name.lower() for f in files)
                has_getters = any('getter' in f.name.lower() for f in files)
                has_mutations = any('mutation' in f.name.lower() for f in files)
                has_actions = any('action' in f.name.lower() for f in files)

            if has_state or has_mutations or has_actions:
                total_real_modules += 1
                skeleton_complete = all([has_state, has_getters, has_mutations, has_actions])
                module_details.append({
                    "module_name": module_name,
                    "files": [f.name for f in files],
                    "state": has_state,
                    "getters": has_getters,
                    "mutations": has_mutations,
                    "actions": has_actions,
                    "complete_skeleton": skeleton_complete
                })
                if skeleton_complete:
                    complete_skeleton_count += 1

        skeleton_score = round(complete_skeleton_count / max(total_real_modules, 1), 2)
        violation_count = len(violation_details)

        if skeleton_score >= 0.8 and violation_count == 0:
            assessment = "HIGH"
        elif skeleton_score >= 0.5 and violation_count <= 1:
            assessment = "MEDIUM"
        else:
            assessment = "LOW"

        self.results["D3_structural_consistency"] = {
            "logical_modules_identified": total_real_modules,
            "modules_with_complete_skeleton": complete_skeleton_count,
            "skeleton_consistency_score": skeleton_score,
            "module_details": module_details,
            "separation_of_concerns_violations": violation_details,
            "violation_count": violation_count,
            "assessment": assessment
        }

    # ---------- Main Analysis Pipeline ----------

    def run_analysis(self):
        """Run full analysis pipeline"""
        print(f"\n{'='*60}")
        print(f"Analyzing project: {self.project_path}")
        print(f"{'='*60}\n")

        if not self.find_store_directory():
            print("[ABORT] Cannot proceed without store directory.")
            return None

        self.find_component_directory()
        self.collect_module_files()
        self.collect_component_files()

        print("\n--- D1: Modularity ---")
        self.detect_modularity()
        print(json.dumps(self.results["D1_modularity"], indent=2))

        print("\n--- D2: Component-Module Mapping Clarity ---")
        self.detect_mapping_clarity()
        print(json.dumps(self.results["D2_mapping_clarity"], indent=2))

        print("\n--- D3: Structural Consistency ---")
        self.detect_structural_consistency()
        print(json.dumps(self.results["D3_structural_consistency"], indent=2))

        print(f"\n{'='*60}")
        print("OVERALL ASSESSMENT SUMMARY")
        print(f"{'='*60}")
        for dim, data in self.results.items():
            if dim != "project":
                print(f"  {dim}: {data.get('assessment', 'N/A')}")

        return self.results

    def export_results(self, output_path=None):
        """Export results to JSON with project name in filename"""
        if output_path is None:
            project_name = self.project_path.name
            output_path = f"bp_detection_result_{project_name}.json"

        output_dir = Path("result")
        output_dir.mkdir(parents=True, exist_ok=True)

        if not Path(output_path).is_absolute() and not Path(output_path).parent.parts:
            output_path = output_dir / output_path
        else:
            output_path = Path(output_path)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n[INFO] Results exported to: {output_path}")


if __name__ == "__main__":
    # ===== PROJECT_PATH =====
    PROJECT_PATH = "./project/YesPlayMusic"
    # ============================

    detector = VuexBPDetector(PROJECT_PATH)
    results = detector.run_analysis()

    if results:
        detector.export_results()