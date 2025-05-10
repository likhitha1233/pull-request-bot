from radon.complexity import cc_visit, cc_rank
import os

def analyze_complexity(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
    except Exception as e:
        return f"❌ Failed to read {file_path}: {e}"

    results = cc_visit(code)
    flagged = []

    for block in results:
        if block.complexity > 10:  # You can tweak this threshold
            flagged.append(f"🔶 Function `{block.name}` in `{file_path}` has complexity {block.complexity} (rank {cc_rank(block.complexity)}).")

    return flagged or [f"✅ No complex functions found in {file_path}."]
