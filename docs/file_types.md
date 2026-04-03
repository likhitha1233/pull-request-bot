# File Type Support

The Pull Request Bot now supports comprehensive file type detection and analysis for a wide range of programming languages, web technologies, configuration files, and documentation.

## Supported File Types

### Programming Languages (25+ languages)
- **Python**: `.py`, `.pyw`, `.pyi`, `.pyc`, `.pyo`, `.pyd`
- **JavaScript**: `.js`, `.jsx`, `.mjs`, `.cjs`
- **TypeScript**: `.ts`, `.tsx`, `.d.ts`
- **Java**: `.java`, `.class`, `.jar`
- **C/C++**: `.c`, `.cpp`, `.cxx`, `.cc`, `.c++`, `.h`, `.hpp`, `.hxx`, `.hh`
- **C#**: `.cs`, `.csx`
- **PHP**: `.php`, `.phtml`, `.php3`, `.php4`, `.php5`, `.phps`, `.phpt`
- **Ruby**: `.rb`, `.rbw`, `.gem`, `.rake`
- **Go**: `.go`
- **Rust**: `.rs`, `.rlib`
- **Swift**: `.swift`
- **Kotlin**: `.kt`, `.kts`, `.km`
- **Scala**: `.scala`, `.sc`, `.sbt`
- **Dart**: `.dart`
- **Lua**: `.lua`
- **Perl**: `.pl`, `.pm`, `.t`, `.pod`
- **R**: `.r`, `.R`, `.RData`, `.rds`
- **MATLAB**: `.m`, `.fig`, `.mat`, `.mex`, `.mexn`, `.mexrs6`
- **Objective-C**: `.m`, `.mm`, `.h`
- **Shell**: `.sh`, `.bash`, `.zsh`, `.fish`, `.csh`, `.tcsh`, `.ksh`
- **PowerShell**: `.ps1`, `.psm1`, `.psd1`, `.ps1xml`
- **SQL**: `.sql`, `.ddl`, `.dml`
- **GraphQL**: `.graphql`, `.gql`, `.graphqls`

### Web Technologies
- **HTML**: `.html`, `.htm`, `.xhtml`, `.html5`
- **CSS**: `.css`, `.scss`, `.sass`, `.less`, `.styl`, `.stylus`
- **Vue**: `.vue`
- **Svelte**: `.svelte`
- **XML**: `.xml`, `.xsl`, `.xsd`, `.xslt`, `.xhtml`, `.svg`

### Configuration & Data Files
- **JSON**: `.json`, `.jsonc`, `.jsonl`
- **YAML**: `.yaml`, `.yml`
- **TOML**: `.toml`
- **INI**: `.ini`, `.cfg`, `.conf`, `.config`

### Package Managers
- **Node.js**: `package.json`, `package-lock.json`, `yarn.lock`, `npm-shrinkwrap.json`
- **Python**: `requirements.txt`, `Pipfile`, `Pipfile.lock`, `poetry.lock`, `pyproject.toml`, `setup.py`
- **Ruby**: `Gemfile`, `Gemfile.lock`
- **Rust**: `Cargo.toml`, `Cargo.lock`
- **Java**: `pom.xml`, `build.gradle`
- **Go**: `go.mod`, `go.sum`, `Gopkg.toml`
- **PHP**: `composer.json`, `composer.lock`
- **Dart**: `pubspec.yaml`, `pubspec.lock`

### Build Tools
- **Make**: `Makefile`, `CMakeLists.txt`
- **JavaScript**: `webpack.config.js`, `rollup.config.js`, `vite.config.js`, `gulpfile.js`, `Gruntfile.js`
- **Transpilers**: `babel.config.js`, `tsconfig.json`, `jsconfig.json`
- **Frameworks**: `angular.json`, `next.config.js`, `nuxt.config.js`, `svelte.config.js`

### CI/CD Files
- **GitHub Actions**: `.github`
- **GitLab CI**: `.gitlab-ci.yml`
- **Travis CI**: `.travis.yml`
- **AppVeyor**: `appveyor.yml`
- **CircleCI**: `circle.yml`
- **Jenkins**: `Jenkinsfile`
- **Azure Pipelines**: `azure-pipelines.yml`
- **Bitbucket**: `bitbucket-pipelines.yml`
- **Docker**: `Dockerfile`, `docker-compose.yml`, `docker-compose.yaml`

### Linting & Formatting
- **JavaScript**: `.eslintrc`, `.prettierrc`, `.editorconfig`
- **Python**: `pylintrc`, `.flake8`, `mypy.ini`, `bandit.yaml`
- **General**: `.jshintrc`, `.jscsrc`, `tox.ini`

### Documentation
- **Markdown**: `.md`, `.markdown`
- **reStructuredText**: `.rst`
- **AsciiDoc**: `.adoc`
- **LaTeX**: `.tex`
- **Plain Text**: `.txt`, `.wiki`

### Version Control
- **Git**: `.gitignore`, `.gitattributes`, `.gitmodules`
- **Mercurial**: `.hgignore`
- **Subversion**: `.svnignore`

### Environment Files
- **Node.js**: `.env`, `.env.local`, `.env.development`, `.env.test`, `.env.production`
- **Python**: `.env`, `.env.example`, `.env.template`

## File Type Categories

### Safe for Analysis
- **Programming**: Source code files that can be analyzed for quality
- **Web**: HTML, CSS, and web framework files
- **Configuration**: Config files, build files, and environment files
- **Documentation**: README files, changelogs, and documentation
- **Package Managers**: Dependency files and lock files
- **Build Tools**: Build configuration files
- **CI/CD**: Continuous integration and deployment files
- **Linting**: Code quality and formatting configuration
- **Version Control**: VCS configuration files
- **Environment**: Environment variable files

### Unsafe (Skipped)
- **Executables**: `.exe`, `.dll`, `.so`, `.dylib`, `.app`
- **Archives**: `.zip`, `.tar`, `.gz`, `.bz2`, `.7z`, `.rar`
- **Images**: `.jpg`, `.png`, `.gif`, `.bmp`, `.svg`, `.pdf`
- **Media**: `.mp3`, `.wav`, `.mp4`, `.avi`, `.mov`
- **Fonts**: `.ttf`, `.otf`, `.woff`, `.woff2`
- **System Files**: `.tmp`, `.bak`, `.DS_Store`, `Thumbs.db`
- **Encrypted**: `.gpg`, `.pgp`, `.p12`, `.pfx`, `.key`
- **Virtual Machines**: `.vmdk`, `.vhd`, `.ova`, `.iso`

## Complexity Analysis Support

The bot supports complexity analysis for the following programming languages:

### Fully Supported
- **Python**, **JavaScript**, **TypeScript**, **Java**, **C/C++**
- **C#**, **PHP**, **Ruby**, **Go**, **Rust**, **Swift**
- **Kotlin**, **Scala**, **Dart**, **Lua**, **Perl**, **R**
- **MATLAB**, **Objective-C**

### Analysis Features
- **Cyclomatic Complexity**: Measures code complexity
- **Function Detection**: Identifies functions and methods
- **Complexity Ranking**: Ranks complexity levels (A-F)
- **Threshold Alerts**: Flags functions with high complexity
- **Language-Specific**: Adapts to different language syntaxes

## File Type Detection

### Automatic Detection
The bot automatically detects file types based on:
- **File Extension**: Primary method for categorization
- **File Name**: For special files without extensions
- **Content Analysis**: For ambiguous file types
- **Path Context**: Considers directory structure

### Categories
- **Programming**: Source code files
- **Web**: Web development files
- **Configuration**: Config and build files
- **Documentation**: Documentation files
- **Data**: Data and database files
- **Unsafe**: Files that should not be analyzed

### Statistics
The bot provides detailed file type statistics:
- **Total Files**: Overall file count
- **Category Breakdown**: Files by category
- **Language Distribution**: Programming languages used
- **Complexity Support**: Files that support complexity analysis
- **Safety Analysis**: Files safe for analysis

## Usage Examples

### File Type Analysis
```python
from bot.file_type_detector import FileTypeDetector

# Get file category
category = FileTypeDetector.get_file_category('app.py')  # 'programming'

# Get language name
language = FileTypeDetector.get_language_name('script.js')  # 'JavaScript'

# Check if safe for analysis
is_safe = FileTypeDetector.is_safe_for_analysis('config.json')  # True

# Check complexity support
supports_complexity = FileTypeDetector.supports_complexity_analysis('code.py')  # True
```

### Statistics
```python
# Analyze file types in a PR
stats = FileTypeDetector.get_file_statistics(files)
# Returns: {'programming': 5, 'configuration': 3, 'documentation': 1}

# Group files by category
grouped = FileTypeDetector.group_files_by_category(files)
# Returns: {'programming': ['app.py', 'utils.js'], 'config': ['package.json']}
```

## Configuration

### Custom File Types
The file type detection can be extended by modifying the `FileTypeDetector` class:

```python
# Add custom file types
FileTypeDetector.PROGRAMMING_LANGUAGES['MyLang'] = {'.mylang', '.my'}
FileTypeDetector.CONFIG_FILES['Custom']['myconfig.yml'] = 'myconfig.yml'
```

### Thresholds
- **Complexity Threshold**: 10 (configurable)
- **File Size Limit**: 10MB (configurable)
- **Analysis Timeout**: 30 seconds (configurable)

## Benefits

### Comprehensive Coverage
- **25+ Programming Languages**: Support for modern and legacy languages
- **Web Technologies**: Full stack web development support
- **Configuration Files**: Build tools, CI/CD, and deployment files
- **Documentation**: README files and technical documentation

### Smart Analysis
- **Language Detection**: Automatic language identification
- **Category Grouping**: Logical file organization
- **Safety Filtering**: Automatic exclusion of unsafe files
- **Complexity Support**: Code quality analysis for supported languages

### Enhanced Monitoring
- **File Type Statistics**: Detailed breakdown of file types
- **Language Distribution**: Programming language usage metrics
- **Analysis Coverage**: Track which files are analyzed
- **Performance Metrics**: File processing performance

This expanded file type support makes the Pull Request Bot suitable for analyzing projects of any size and technology stack, from simple scripts to complex multi-language applications.
