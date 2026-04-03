"""
File type detection and analysis utilities for Pull Request Bot
"""

import os
import re
from typing import Dict, List, Set, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class FileTypeDetector:
    """Advanced file type detection and categorization"""
    
    # Programming languages with their common extensions
    PROGRAMMING_LANGUAGES = {
        'Python': {'.py', '.pyw', '.pyi', '.pyc', '.pyo', '.pyd'},
        'JavaScript': {'.js', '.jsx', '.mjs', '.cjs'},
        'TypeScript': {'.ts', '.tsx', '.d.ts'},
        'Java': {'.java', '.class', '.jar'},
        'C/C++': {'.c', '.cpp', '.cxx', '.cc', '.c++', '.h', '.hpp', '.hxx', '.hh'},
        'C#': {'.cs', '.csx'},
        'PHP': {'.php', '.phtml', '.php3', '.php4', '.php5', '.phps', '.phpt'},
        'Ruby': {'.rb', '.rbw', '.gem', '.rake'},
        'Go': {'.go'},
        'Rust': {'.rs', '.rlib'},
        'Swift': {'.swift'},
        'Kotlin': {'.kt', '.kts', '.km'},
        'Scala': {'.scala', '.sc', '.sbt'},
        'Dart': {'.dart'},
        'Lua': {'.lua'},
        'Perl': {'.pl', '.pm', '.t', '.pod'},
        'R': {'.r', '.R', '.RData', '.rds'},
        'MATLAB': {'.m', '.fig', '.mat', '.mex', '.mexn', '.mexrs6'},
        'Objective-C': {'.m', '.mm', '.h'},
        'Shell': {'.sh', '.bash', '.zsh', '.fish', '.csh', '.tcsh', '.ksh'},
        'PowerShell': {'.ps1', '.psm1', '.psd1', '.ps1xml'},
        'SQL': {'.sql', '.ddl', '.dml'},
        'GraphQL': {'.graphql', '.gql', '.graphqls'},
    }
    
    # Web technologies
    WEB_TECHNOLOGIES = {
        'HTML': {'.html', '.htm', '.xhtml', '.html5'},
        'CSS': {'.css', '.scss', '.sass', '.less', '.styl', '.stylus'},
        'Vue': {'.vue'},
        'Svelte': {'.svelte'},
        'XML': {'.xml', '.xsl', '.xsd', '.xslt', '.xhtml', '.svg'},
        'JSON': {'.json', '.jsonc', '.jsonl'},
        'YAML': {'.yaml', '.yml'},
        'TOML': {'.toml'},
        'INI': {'.ini', '.cfg', '.conf', '.config'},
    }
    
    # Configuration and build files
    CONFIG_FILES = {
        'Package Managers': {
            'package.json', 'package-lock.json', 'yarn.lock', 'npm-shrinkwrap.json',
            'composer.json', 'composer.lock', 'requirements.txt', 'Pipfile', 'Pipfile.lock',
            'poetry.lock', 'pyproject.toml', 'setup.py', 'setup.cfg', 'tox.ini',
            'Gemfile', 'Gemfile.lock', 'Rakefile', 'Podfile', 'Podfile.lock',
            'Cargo.toml', 'Cargo.lock', 'pom.xml', 'build.gradle', 'gradle.properties',
            'go.mod', 'go.sum', 'Gopkg.toml', 'pubspec.yaml', 'pubspec.lock',
            'composer.phar', 'yarn.lock', 'pnpm-lock.yaml'
        },
        'Build Tools': {
            'Makefile', 'CMakeLists.txt', 'configure', 'configure.ac', 'Makefile.am',
            'webpack.config.js', 'webpack.config.ts', 'rollup.config.js', 'vite.config.js',
            'vite.config.ts', 'gulpfile.js', 'Gruntfile.js', 'babel.config.js',
            '.babelrc', 'babel.config.json', 'tsconfig.json', 'jsconfig.json',
            'angular.json', 'next.config.js', 'nuxt.config.js', 'svelte.config.js'
        },
        'CI/CD': {
            '.github', '.gitlab-ci.yml', '.travis.yml', 'appveyor.yml', 'circle.yml',
            'Jenkinsfile', 'azure-pipelines.yml', 'bitbucket-pipelines.yml',
            'Dockerfile', 'docker-compose.yml', 'docker-compose.yaml',
            'docker-compose.override.yml', '.dockerignore', 'Dockerfile.dev',
            'Dockerfile.prod', 'docker-compose.prod.yml'
        },
        'Linting/Formatting': {
            '.eslintrc', '.eslintrc.js', '.eslintrc.json', '.eslintrc.yml', '.eslintrc.yaml',
            '.prettierrc', '.prettierrc.js', '.prettierrc.json', '.prettierrc.yml',
            '.prettierrc.yaml', '.editorconfig', '.jshintrc', '.jscsrc',
            'pylintrc', '.pylintrc', '.flake8', 'setup.cfg', 'mypy.ini',
            '.mypy.ini', 'bandit.yaml', '.bandit', 'tox.ini'
        },
        'Version Control': {
            '.gitignore', '.gitattributes', '.gitmodules', '.hgignore', '.svnignore',
            '.bzrignore', 'CVS', '.cvsignore'
        },
        'Environment': {
            '.env', '.env.local', '.env.development', '.env.test', '.env.production',
            '.env.staging', '.env.example', '.env.template', '.env.dist'
        },
        'Documentation': {
            'README.md', 'README.rst', 'README.txt', 'CHANGELOG.md', 'LICENSE',
            'LICENSE.txt', 'LICENSE.md', 'CONTRIBUTING.md', 'CODE_OF_CONDUCT.md',
            'SECURITY.md', 'SUPPORT.md', 'HISTORY.md', 'docs', 'doc'
        }
    }
    
    # Data and database files
    DATA_FILES = {
        'Database': {'.sql', '.ddl', '.dml', '.db', '.sqlite', '.sqlite3', '.dump'},
        'Data Formats': {'.csv', '.tsv', '.json', '.xml', '.yaml', '.yml', '.toml'},
        'Logs': {'.log', '.out', '.err', '.trace', '.debug'},
    }
    
    # Unsafe file types (should not be analyzed)
    UNSAFE_EXTENSIONS = {
        # Executables and binaries
        '.exe', '.dll', '.so', '.dylib', '.app', '.deb', '.rpm', '.msi', '.dmg',
        '.pkg', '.bin', '.run', '.out', '.elf',
        
        # Archives and compressed files
        '.zip', '.tar', '.gz', '.bz2', '.xz', '.7z', '.rar', '.arj', '.lha',
        '.lzh', '.cab', '.ace', '.sit', '.sitx', '.sea', '.binhex', '.hqx',
        
        # Images and media
        '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp',
        '.svg', '.ico', '.psd', '.ai', '.eps', '.pdf', '.doc', '.docx',
        '.xls', '.xlsx', '.ppt', '.pptx', '.odt', '.ods', '.odp',
        
        # Audio and video
        '.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.mp4', '.avi',
        '.mov', '.wmv', '.flv', '.webm', '.mkv', '.m4v', '.3gp',
        
        # Fonts
        '.ttf', '.otf', '.woff', '.woff2', '.eot', '.fon', '.pfb', '.pfm',
        
        # System and temporary files
        '.tmp', '.temp', '.bak', '.backup', '.old', '.orig', '.swp',
        '.swo', '.DS_Store', 'Thumbs.db', 'desktop.ini', '.lnk',
        
        # Encrypted and protected files
        '.gpg', '.pgp', '.asc', '.p12', '.pfx', '.pem', '.key', '.crt',
        '.cer', '.der', '.csr', '.p7b', '.p7c', '.p7s', '.p7m',
        
        # Virtual machine files
        '.vmdk', '.vhd', '.vhdx', '.vdi', '.ova', '.ovf', '.qcow2',
        '.qcow', '.img', '.iso', '.dmg', '.cdr'
    }
    
    @classmethod
    def get_file_category(cls, file_path: str) -> str:
        """Get the category of a file based on its extension and name"""
        filename = os.path.basename(file_path)
        file_ext = os.path.splitext(filename)[1].lower()
        
        # Check unsafe files first
        if file_ext in cls.UNSAFE_EXTENSIONS or filename in cls.UNSAFE_EXTENSIONS:
            return 'unsafe'
        
        # Check special files (no extension)
        if not file_ext:
            for category, files in cls.CONFIG_FILES.items():
                if filename in files:
                    return category.lower().replace(' ', '_')
            return 'unknown'
        
        # Check programming languages
        for language, extensions in cls.PROGRAMMING_LANGUAGES.items():
            if file_ext in extensions:
                return 'programming'
        
        # Check web technologies
        for tech, extensions in cls.WEB_TECHNOLOGIES.items():
            if file_ext in extensions:
                return 'web'
        
        # Check configuration files
        for category, files in cls.CONFIG_FILES.items():
            if filename in files or file_ext in {os.path.splitext(f)[1] for f in files if '.' in f}:
                return category.lower().replace(' ', '_')
        
        # Check data files
        for category, extensions in cls.DATA_FILES.items():
            if file_ext in extensions:
                return category.lower().replace(' ', '_')
        
        # Check documentation
        if file_ext in {'.md', '.markdown', '.rst', '.adoc', '.txt', '.tex', '.wiki'}:
            return 'documentation'
        
        return 'other'
    
    @classmethod
    def get_language_name(cls, file_path: str) -> Optional[str]:
        """Get the programming language name for a file"""
        filename = os.path.basename(file_path)
        file_ext = os.path.splitext(filename)[1].lower()
        
        for language, extensions in cls.PROGRAMMING_LANGUAGES.items():
            if file_ext in extensions:
                return language
        
        return None
    
    @classmethod
    def is_safe_for_analysis(cls, file_path: str) -> bool:
        """Check if a file is safe for code analysis"""
        category = cls.get_file_category(file_path)
        return category != 'unsafe'
    
    @classmethod
    def supports_complexity_analysis(cls, file_path: str) -> bool:
        """Check if a file supports complexity analysis"""
        language = cls.get_language_name(file_path)
        if not language:
            return False
        
        # Languages supported by radon complexity analysis
        supported_languages = {
            'Python', 'JavaScript', 'TypeScript', 'Java', 'C/C++',
            'C#', 'PHP', 'Ruby', 'Go', 'Rust', 'Swift', 'Kotlin',
            'Scala', 'Dart', 'Lua', 'Perl', 'R', 'MATLAB', 'Objective-C'
        }
        
        return language in supported_languages
    
    @classmethod
    def get_file_statistics(cls, file_paths: List[str]) -> Dict[str, int]:
        """Get statistics about file types in the given paths"""
        stats = {}
        
        for file_path in file_paths:
            category = cls.get_file_category(file_path)
            stats[category] = stats.get(category, 0) + 1
        
        return stats
    
    @classmethod
    def group_files_by_category(cls, file_paths: List[str]) -> Dict[str, List[str]]:
        """Group files by their category"""
        grouped = {}
        
        for file_path in file_paths:
            category = cls.get_file_category(file_path)
            if category not in grouped:
                grouped[category] = []
            grouped[category].append(file_path)
        
        return grouped


def analyze_file_types(file_paths: List[str]) -> Dict[str, any]:
    """Analyze file types in a list of file paths"""
    detector = FileTypeDetector()
    
    # Get file statistics
    stats = detector.get_file_statistics(file_paths)
    
    # Group files by category
    grouped = detector.group_files_by_category(file_paths)
    
    # Get programming languages
    programming_files = []
    for file_path in file_paths:
        if detector.get_language_name(file_path):
            programming_files.append(file_path)
    
    return {
        'total_files': len(file_paths),
        'file_statistics': stats,
        'grouped_files': grouped,
        'programming_files': programming_files,
        'programming_languages': list(set(
            detector.get_language_name(f) for f in programming_files
        )),
        'safe_for_analysis': len([f for f in file_paths if detector.is_safe_for_analysis(f)]),
        'supports_complexity': len([f for f in file_paths if detector.supports_complexity_analysis(f)])
    }


if __name__ == '__main__':
    # Example usage
    test_files = [
        'app.py', 'index.js', 'styles.css', 'config.json', 'README.md',
        'Dockerfile', 'package.json', 'Makefile', '.gitignore', 'data.csv',
        'malware.exe', 'image.jpg', 'document.pdf'
    ]
    
    analysis = analyze_file_types(test_files)
    print("File Type Analysis:")
    print(f"Total files: {analysis['total_files']}")
    print(f"File statistics: {analysis['file_statistics']}")
    print(f"Programming languages: {analysis['programming_languages']}")
    print(f"Safe for analysis: {analysis['safe_for_analysis']}")
    print(f"Supports complexity: {analysis['supports_complexity']}")
