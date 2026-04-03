import logging
import os
from radon.complexity import cc_visit, cc_rank

# Configure logger
logger = logging.getLogger(__name__)

# Supported file types for complexity analysis
COMPLEXITY_LANGUAGES = {
    '.py': 'Python',
    '.js': 'JavaScript', 
    '.jsx': 'JavaScript',
    '.ts': 'TypeScript',
    '.tsx': 'TypeScript',
    '.java': 'Java',
    '.cpp': 'C++',
    '.c': 'C',
    '.h': 'C/C++ Header',
    '.hpp': 'C++ Header',
    '.cs': 'C#',
    '.php': 'PHP',
    '.rb': 'Ruby',
    '.go': 'Go',
    '.rs': 'Rust',
    '.swift': 'Swift',
    '.kt': 'Kotlin',
    '.scala': 'Scala',
    '.dart': 'Dart',
    '.lua': 'Lua',
    '.perl': 'Perl',
    '.pl': 'Perl',
    '.r': 'R',
    '.R': 'R',
    '.m': 'Objective-C/MATLAB'
}

def analyze_complexity(file_path):
    """Analyze code complexity for supported file types"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
    except (IOError, OSError, UnicodeDecodeError) as e:
        logger.error(f"Failed to read {file_path}: {e}")
        return f"❌ Failed to read {file_path}: {e}"

    file_ext = os.path.splitext(file_path)[1].lower()
    
    # Check if file type is supported for complexity analysis
    if file_ext not in COMPLEXITY_LANGUAGES:
        language = COMPLEXITY_LANGUAGES.get(file_ext, 'Unknown')
        return f"⚠️ Complexity analysis not supported for {language} files: {file_path}"

    try:
        results = cc_visit(code)
        flagged = []

        for block in results:
            if block.complexity > 10:  # You can tweak this threshold
                flagged.append(f"🔶 Function `{block.name}` in `{file_path}` has complexity {block.complexity} (rank {cc_rank(block.complexity)}).")

        return flagged or [f"✅ No complex functions found in {file_path}."]
        
    except Exception as e:
        logger.error(f"Error analyzing complexity for {file_path}: {e}")
        return f"❌ Error analyzing complexity for {file_path}: {e}"
