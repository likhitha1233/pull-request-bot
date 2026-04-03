"""
Production-ready use cases layer with clean architecture
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from bot.config import get_config
from bot.error_handling import BotError, ProcessingError, ValidationError
from bot.logging_system import get_logger, log_performance, log_context
from bot.monitoring import get_metrics_collector
from bot.repositories import get_repository_manager, PullRequest, AnalysisResult, FileAnalysis


@dataclass
class PullRequestAnalysisRequest:
    """Pull request analysis request"""
    pr_number: int
    include_quality_analysis: bool = True
    include_complexity_analysis: bool = True
    include_diff_summary: bool = True
    include_file_analysis: bool = True
    custom_threshold: Optional[float] = None


@dataclass
class PullRequestAnalysisResponse:
    """Pull request analysis response"""
    success: bool
    analysis_result: Optional[AnalysisResult] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class UseCase(ABC):
    """Base use case class"""
    
    def __init__(self, name: str):
        self.name = name
        self.config = get_config()
        self.logger = get_logger(f"usecase.{name}")
        self.repository_manager = get_repository_manager()
        self.metrics_collector = get_metrics_collector()
    
    @abstractmethod
    async def execute(self, *args, **kwargs) -> Any:
        """Execute the use case"""
        pass


class AnalyzePullRequestUseCase(UseCase):
    """Use case for analyzing pull requests"""
    
    def __init__(self):
        super().__init__("analyze_pull_request")
    
    @log_performance
    async def execute(self, request: PullRequestAnalysisRequest) -> PullRequestAnalysisResponse:
        """Analyze a pull request"""
        try:
            with log_context(self.logger, pr_number=request.pr_number):
                self.logger.info(f"Starting analysis for PR #{request.pr_number}")
                
                # Get pull request data
                pr = await self._get_pull_request(request.pr_number)
                if not pr:
                    return PullRequestAnalysisResponse(
                        success=False,
                        error_message=f"Pull request #{request.pr_number} not found"
                    )
                
                # Get file list
                files = await self._get_pull_request_files(request.pr_number)
                pr.files = files
                
                # Perform analysis
                analysis_result = await self._perform_analysis(pr, request)
                
                # Post analysis results if configured
                await self._post_analysis_results(request.pr_number, analysis_result)
                
                self.logger.info(f"Analysis completed for PR #{request.pr_number}")
                
                return PullRequestAnalysisResponse(
                    success=True,
                    analysis_result=analysis_result,
                    metadata={
                        "pr_number": request.pr_number,
                        "files_analyzed": len(files),
                        "analysis_duration": datetime.utcnow().isoformat()
                    }
                )
        
        except Exception as e:
            self.logger.error(f"Error analyzing PR #{request.pr_number}: {e}")
            return PullRequestAnalysisResponse(
                success=False,
                error_message=str(e)
            )
    
    async def _get_pull_request(self, pr_number: int) -> Optional[PullRequest]:
        """Get pull request from repository"""
        github_repo = self.repository_manager.get_github_repository()
        return await github_repo.get_pull_request(pr_number)
    
    async def _get_pull_request_files(self, pr_number: int) -> List[str]:
        """Get pull request files from repository"""
        github_repo = self.repository_manager.get_github_repository()
        return await github_repo.get_pull_request_files(pr_number)
    
    async def _perform_analysis(self, pr: PullRequest, request: PullRequestAnalysisRequest) -> AnalysisResult:
        """Perform comprehensive analysis"""
        file_analyses = []
        total_quality_score = 0.0
        all_issues = []
        all_recommendations = []
        
        # Analyze each file
        for file_path in pr.files:
            file_analysis = await self._analyze_file(file_path, request)
            file_analyses.append(file_analysis)
            
            if file_analysis.quality_score > 0:
                total_quality_score += file_analysis.quality_score
            
            all_issues.extend(file_analysis.issues)
        
        # Calculate overall quality score
        overall_quality_score = total_quality_score / len(file_analyses) if file_analyses else 0.0
        
        # Generate summary
        summary = await self._generate_summary(pr, file_analyses)
        
        # Generate recommendations
        recommendations = await self._generate_recommendations(pr, file_analyses, all_issues)
        
        return AnalysisResult(
            pr_number=pr.number,
            overall_quality_score=overall_quality_score,
            file_analyses=file_analyses,
            summary=summary,
            recommendations=recommendations,
            issues=all_issues,
            metadata={
                "analysis_timestamp": datetime.utcnow().isoformat(),
                "files_count": len(file_analyses),
                "threshold_used": request.custom_threshold or self.config.performance.code_quality_threshold
            }
        )
    
    async def _analyze_file(self, file_path: str, request: PullRequestAnalysisRequest) -> FileAnalysis:
        """Analyze a single file"""
        try:
            # Get file info
            file_info = await self._get_file_info(file_path)
            
            # Perform quality analysis
            quality_score = 0.0
            if request.include_quality_analysis:
                quality_score = await self._analyze_file_quality(file_path)
            
            # Perform complexity analysis
            complexity_score = 0.0
            issues = []
            if request.include_complexity_analysis:
                complexity_result = await self._analyze_file_complexity(file_path)
                complexity_score = complexity_result.get("score", 0.0)
                issues.extend(complexity_result.get("issues", []))
            
            return FileAnalysis(
                file_path=file_path,
                file_type=file_info["type"],
                size_bytes=file_info["size"],
                lines_of_code=file_info["lines_of_code"],
                complexity_score=complexity_score,
                quality_score=quality_score,
                issues=issues,
                metadata={
                    "analyzed_at": datetime.utcnow().isoformat()
                }
            )
        
        except Exception as e:
            self.logger.error(f"Error analyzing file {file_path}: {e}")
            return FileAnalysis(
                file_path=file_path,
                file_type="unknown",
                size_bytes=0,
                lines_of_code=0,
                complexity_score=0.0,
                quality_score=0.0,
                issues=[f"Analysis failed: {str(e)}"],
                metadata={"error": str(e)}
            )
    
    async def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get file information"""
        try:
            full_path = Path(file_path)
            
            if not full_path.exists():
                return {"type": "unknown", "size": 0, "lines_of_code": 0}
            
            size = full_path.stat().st_size
            
            # Count lines of code for text files
            lines_of_code = 0
            if full_path.is_file() and size < 10 * 1024 * 1024:  # 10MB limit
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        lines_of_code = sum(1 for _ in f)
                except UnicodeDecodeError:
                    # Not a text file
                    pass
            
            # Determine file type
            file_type = full_path.suffix.lower()
            if not file_type:
                file_type = "unknown"
            
            return {
                "type": file_type,
                "size": size,
                "lines_of_code": lines_of_code
            }
        
        except Exception as e:
            self.logger.error(f"Error getting file info for {file_path}: {e}")
            return {"type": "unknown", "size": 0, "lines_of_code": 0}
    
    async def _analyze_file_quality(self, file_path: str) -> float:
        """Analyze file quality"""
        try:
            from bot.services import get_service_manager
            service_manager = get_service_manager()
            analysis_service = service_manager.get_service("analysis")
            
            if not analysis_service:
                return 0.0
            
            # Read file content
            full_path = Path(file_path)
            if not full_path.exists():
                return 0.0
            
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Analyze quality
            return await analysis_service.analyze_code_quality(content)
        
        except Exception as e:
            self.logger.error(f"Error analyzing quality for {file_path}: {e}")
            return 0.0
    
    async def _analyze_file_complexity(self, file_path: str) -> Dict[str, Any]:
        """Analyze file complexity"""
        try:
            from bot.services import get_service_manager
            service_manager = get_service_manager()
            analysis_service = service_manager.get_service("analysis")
            
            if not analysis_service:
                return {"score": 0.0, "issues": []}
            
            # Analyze complexity
            complexity_issues = await analysis_service.analyze_complexity(file_path)
            
            # Calculate complexity score based on issues
            score = max(0.0, 10.0 - len(complexity_issues))
            
            return {
                "score": score,
                "issues": complexity_issues
            }
        
        except Exception as e:
            self.logger.error(f"Error analyzing complexity for {file_path}: {e}")
            return {"score": 0.0, "issues": [f"Complexity analysis failed: {str(e)}"]}
    
    async def _generate_summary(self, pr: PullRequest, file_analyses: List[FileAnalysis]) -> str:
        """Generate analysis summary"""
        try:
            summary_parts = [
                f"## Pull Request Analysis Summary",
                f"**PR #{pr.number}: {pr.title}**",
                f"**Author:** {pr.author}",
                f"**Files Changed:** {len(file_analyses)}",
                f"**Overall Quality Score:** {self._calculate_overall_score(file_analyses):.1f}/100",
                "",
                "### File Analysis:",
            ]
            
            for file_analysis in file_analyses:
                summary_parts.append(
                    f"- **{file_analysis.file_path}**: "
                    f"Quality {file_analysis.quality_score:.1f}, "
                    f"Complexity {file_analysis.complexity_score:.1f}"
                )
                
                if file_analysis.issues:
                    for issue in file_analysis.issues[:3]:  # Limit to 3 issues per file
                        summary_parts.append(f"  - {issue}")
            
            return "\n".join(summary_parts)
        
        except Exception as e:
            self.logger.error(f"Error generating summary: {e}")
            return f"Error generating summary: {str(e)}"
    
    async def _generate_recommendations(self, pr: PullRequest, file_analyses: List[FileAnalysis], issues: List[str]) -> List[str]:
        """Generate recommendations"""
        recommendations = []
        
        # Quality-based recommendations
        low_quality_files = [f for f in file_analyses if f.quality_score < 50]
        if low_quality_files:
            recommendations.append(
                f"Consider improving code quality in {len(low_quality_files)} file(s) "
                f"with low quality scores"
            )
        
        # Complexity-based recommendations
        high_complexity_files = [f for f in file_analyses if f.complexity_score < 5]
        if high_complexity_files:
            recommendations.append(
                f"Consider refactoring {len(high_complexity_files)} file(s) "
                f"with high complexity"
            )
        
        # Issue-based recommendations
        if len(issues) > 10:
            recommendations.append("Consider addressing the high number of issues found")
        
        # Size-based recommendations
        large_files = [f for f in file_analyses if f.size_bytes > 100 * 1024]  # 100KB
        if large_files:
            recommendations.append(
                f"Consider breaking down {len(large_files)} large file(s) "
                f"for better maintainability"
            )
        
        return recommendations
    
    def _calculate_overall_score(self, file_analyses: List[FileAnalysis]) -> float:
        """Calculate overall quality score"""
        if not file_analyses:
            return 0.0
        
        valid_scores = [f.quality_score for f in file_analyses if f.quality_score > 0]
        if not valid_scores:
            return 0.0
        
        return sum(valid_scores) / len(valid_scores)
    
    async def _post_analysis_results(self, pr_number: int, analysis_result: AnalysisResult) -> None:
        """Post analysis results to pull request"""
        try:
            if not self.config.features.enable_llm_feedback:
                return
            
            github_repo = self.repository_manager.get_github_repository()
            
            # Create summary comment
            summary_comment = f"""
## 🤖 Pull Request Analysis Results

**Overall Quality Score:** {analysis_result.overall_quality_score:.1f}/100

### Summary
{analysis_result.summary}

### Recommendations
{chr(10).join(f"- {rec}" for rec in analysis_result.recommendations)}

---
*Analysis performed by Pull Request Bot*
"""
            
            await github_repo.create_comment(pr_number, summary_comment)
            
        except Exception as e:
            self.logger.error(f"Error posting analysis results: {e}")


class ValidatePullRequestUseCase(UseCase):
    """Use case for validating pull requests"""
    
    def __init__(self):
        super().__init__("validate_pull_request")
    
    async def execute(self, pr_number: int) -> Dict[str, Any]:
        """Validate a pull request"""
        try:
            with log_context(self.logger, pr_number=pr_number):
                self.logger.info(f"Validating PR #{pr_number}")
                
                # Get pull request
                github_repo = self.repository_manager.get_github_repository()
                pr = await github_repo.get_pull_request(pr_number)
                
                if not pr:
                    return {"valid": False, "errors": ["Pull request not found"]}
                
                # Perform validations
                validations = await self._perform_validations(pr)
                
                return {
                    "valid": validations["valid"],
                    "errors": validations["errors"],
                    "warnings": validations["warnings"],
                    "metadata": validations["metadata"]
                }
        
        except Exception as e:
            self.logger.error(f"Error validating PR #{pr_number}: {e}")
            return {"valid": False, "errors": [str(e)]}
    
    async def _perform_validations(self, pr: PullRequest) -> Dict[str, Any]:
        """Perform all validations"""
        errors = []
        warnings = []
        
        # Validate title
        if len(pr.title) < 10:
            errors.append("Title too short (minimum 10 characters)")
        
        # Validate description
        if len(pr.description) < 15:
            errors.append("Description too short (minimum 15 characters)")
        
        # Check for required keywords
        required_keywords = ["fix", "add", "update", "remove", "implement", "refactor"]
        has_keyword = any(keyword in pr.title.lower() for keyword in required_keywords)
        if not has_keyword:
            warnings.append("Title should contain a keyword indicating the type of change")
        
        # Validate file count
        if len(pr.files) > 50:
            warnings.append("Large number of files changed (consider splitting into smaller PRs)")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "metadata": {
                "title_length": len(pr.title),
                "description_length": len(pr.description),
                "files_count": len(pr.files),
                "has_keyword": has_keyword
            }
        }


class UseCaseManager:
    """Use case manager for coordinating use cases"""
    
    def __init__(self):
        self.logger = get_logger("usecase_manager")
        self._analyze_pr_use_case = None
        self._validate_pr_use_case = None
    
    def get_analyze_pull_request_use_case(self) -> AnalyzePullRequestUseCase:
        """Get analyze pull request use case"""
        if self._analyze_pr_use_case is None:
            self._analyze_pr_use_case = AnalyzePullRequestUseCase()
        return self._analyze_pr_use_case
    
    def get_validate_pull_request_use_case(self) -> ValidatePullRequestUseCase:
        """Get validate pull request use case"""
        if self._validate_pr_use_case is None:
            self._validate_pr_use_case = ValidatePullRequestUseCase()
        return self._validate_pr_use_case
    
    async def initialize_all(self) -> None:
        """Initialize all use cases"""
        self.logger.info("Initializing use cases")
        
        # Use cases are initialized lazily, no explicit initialization needed
        
        self.logger.info("Use cases initialized")
    
    async def cleanup_all(self) -> None:
        """Cleanup all use cases"""
        self.logger.info("Cleaning up use cases")
        
        # No explicit cleanup needed for current implementations
        
        self.logger.info("Use cases cleaned up")


# Global use case manager instance
_usecase_manager: Optional[UseCaseManager] = None


def get_usecase_manager() -> UseCaseManager:
    """Get global use case manager instance"""
    global _usecase_manager
    if _usecase_manager is None:
        _usecase_manager = UseCaseManager()
    return _usecase_manager
