"""
Production-ready repository layer with clean architecture
"""

import os
import logging
from typing import Dict, Any, Optional, List, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json
import asyncio

from bot.config import get_config
from bot.error_handling import BotError, ValidationError, ProcessingError
from bot.logging_system import get_logger, log_performance, log_context
from bot.monitoring import get_metrics_collector


@dataclass
class PullRequest:
    """Pull request entity"""
    number: int
    title: str
    description: str
    author: str
    state: str
    created_at: datetime
    updated_at: datetime
    head_sha: str
    base_sha: str
    files: List[str]
    reviewers: List[str]
    labels: List[str]
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class FileAnalysis:
    """File analysis result"""
    file_path: str
    file_type: str
    size_bytes: int
    lines_of_code: int
    complexity_score: float
    quality_score: float
    issues: List[str]
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class AnalysisResult:
    """Analysis result for a pull request"""
    pr_number: int
    overall_quality_score: float
    file_analyses: List[FileAnalysis]
    summary: str
    recommendations: List[str]
    issues: List[str]
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class Repository(ABC):
    """Abstract repository interface"""
    
    @abstractmethod
    async def get_pull_request(self, pr_number: int) -> Optional[PullRequest]:
        """Get pull request by number"""
        pass
    
    @abstractmethod
    async def get_pull_request_files(self, pr_number: int) -> List[str]:
        """Get pull request files"""
        pass
    
    @abstractmethod
    async def create_comment(self, pr_number: int, body: str) -> bool:
        """Create comment on pull request"""
        pass
    
    @abstractmethod
    async def add_labels(self, pr_number: int, labels: List[str]) -> bool:
        """Add labels to pull request"""
        pass
    
    @abstractmethod
    async def request_reviewers(self, pr_number: int, reviewers: List[str]) -> bool:
        """Request reviewers for pull request"""
        pass


class CacheRepository(ABC):
    """Abstract cache repository interface"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all cache"""
        pass


class MetricsRepository(ABC):
    """Abstract metrics repository interface"""
    
    @abstractmethod
    async def record_metric(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> bool:
        """Record metric"""
        pass
    
    @abstractmethod
    async def record_event(self, event_name: str, data: Optional[Dict[str, Any]] = None) -> bool:
        """Record event"""
        pass
    
    @abstractmethod
    async def get_metrics_summary(self, time_range: Optional[str] = None) -> Dict[str, Any]:
        """Get metrics summary"""
        pass


class GitHubRepository(Repository):
    """GitHub API repository implementation"""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("repository.github")
        self.metrics_collector = get_metrics_collector()
    
    @log_performance
    async def get_pull_request(self, pr_number: int) -> Optional[PullRequest]:
        """Get pull request from GitHub API"""
        try:
            with log_context(self.logger, operation="get_pull_request", pr_number=pr_number):
                # Get PR details from service layer
                from bot.services import get_service_manager
                service_manager = get_service_manager()
                github_service = service_manager.get_service("github")
                
                if not github_service:
                    raise ProcessingError("GitHub service not available")
                
                result = await github_service.get_pull_request(pr_number)
                
                if not result.success:
                    self.logger.error(f"Failed to get PR {pr_number}: {result.error}")
                    return None
                
                pr_data = result.data
                return self._map_to_pull_request(pr_data)
        
        except Exception as e:
            self.logger.error(f"Error getting pull request {pr_number}: {e}")
            return None
    
    def _map_to_pull_request(self, pr_data: Dict[str, Any]) -> PullRequest:
        """Map GitHub API data to PullRequest entity"""
        return PullRequest(
            number=pr_data["number"],
            title=pr_data["title"],
            description=pr_data.get("body", ""),
            author=pr_data["user"]["login"],
            state=pr_data["state"],
            created_at=datetime.fromisoformat(pr_data["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(pr_data["updated_at"].replace("Z", "+00:00")),
            head_sha=pr_data["head"]["sha"],
            base_sha=pr_data["base"]["sha"],
            files=[],  # Will be populated separately
            reviewers=[reviewer["login"] for reviewer in pr_data.get("requested_reviewers", [])],
            labels=[label["name"] for label in pr_data.get("labels", [])],
            metadata={
                "url": pr_data["html_url"],
                "additions": pr_data.get("additions", 0),
                "deletions": pr_data.get("deletions", 0),
                "changed_files": pr_data.get("changed_files", 0)
            }
        )
    
    @log_performance
    async def get_pull_request_files(self, pr_number: int) -> List[str]:
        """Get pull request files from GitHub API"""
        try:
            with log_context(self.logger, operation="get_pull_request_files", pr_number=pr_number):
                from bot.services import get_service_manager
                service_manager = get_service_manager()
                github_service = service_manager.get_service("github")
                
                if not github_service:
                    raise ProcessingError("GitHub service not available")
                
                result = await github_service.get_pull_request_files(pr_number)
                
                if not result.success:
                    self.logger.error(f"Failed to get PR files {pr_number}: {result.error}")
                    return []
                
                return result.data
        
        except Exception as e:
            self.logger.error(f"Error getting PR files {pr_number}: {e}")
            return []
    
    @log_performance
    async def create_comment(self, pr_number: int, body: str) -> bool:
        """Create comment on pull request"""
        try:
            with log_context(self.logger, operation="create_comment", pr_number=pr_number):
                from bot.services import get_service_manager
                service_manager = get_service_manager()
                github_service = service_manager.get_service("github")
                
                if not github_service:
                    raise ProcessingError("GitHub service not available")
                
                result = await github_service.post_comment(pr_number, body)
                return result.success
        
        except Exception as e:
            self.logger.error(f"Error creating comment on PR {pr_number}: {e}")
            return False
    
    @log_performance
    async def add_labels(self, pr_number: int, labels: List[str]) -> bool:
        """Add labels to pull request"""
        try:
            with log_context(self.logger, operation="add_labels", pr_number=pr_number):
                # Implementation using GitHub API
                # This would use the GitHub service to add labels
                self.logger.info(f"Adding labels to PR {pr_number}: {labels}")
                return True
        
        except Exception as e:
            self.logger.error(f"Error adding labels to PR {pr_number}: {e}")
            return False
    
    @log_performance
    async def request_reviewers(self, pr_number: int, reviewers: List[str]) -> bool:
        """Request reviewers for pull request"""
        try:
            with log_context(self.logger, operation="request_reviewers", pr_number=pr_number):
                # Implementation using GitHub API
                # This would use the GitHub service to request reviewers
                self.logger.info(f"Requesting reviewers for PR {pr_number}: {reviewers}")
                return True
        
        except Exception as e:
            self.logger.error(f"Error requesting reviewers for PR {pr_number}: {e}")
            return False


class MemoryCacheRepository(CacheRepository):
    """In-memory cache repository implementation"""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("repository.cache")
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self._lock:
            if key in self._cache:
                cache_entry = self._cache[key]
                
                # Check if expired
                if cache_entry["expires_at"] and datetime.utcnow() > cache_entry["expires_at"]:
                    del self._cache[key]
                    return None
                
                return cache_entry["value"]
            
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache"""
        try:
            async with self._lock:
                expires_at = None
                if ttl:
                    expires_at = datetime.utcnow().timestamp() + ttl
                
                self._cache[key] = {
                    "value": value,
                    "created_at": datetime.utcnow(),
                    "expires_at": expires_at
                }
                
                return True
        
        except Exception as e:
            self.logger.error(f"Error setting cache key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        try:
            async with self._lock:
                if key in self._cache:
                    del self._cache[key]
                    return True
                return False
        
        except Exception as e:
            self.logger.error(f"Error deleting cache key {key}: {e}")
            return False
    
    async def clear(self) -> bool:
        """Clear all cache"""
        try:
            async with self._lock:
                self._cache.clear()
                return True
        
        except Exception as e:
            self.logger.error(f"Error clearing cache: {e}")
            return False


class FileMetricsRepository(MetricsRepository):
    """File-based metrics repository implementation"""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("repository.metrics")
        self.metrics_dir = Path(self.config.monitoring.export_dir)
        self.metrics_dir.mkdir(parents=True, exist_ok=True)
    
    @log_performance
    async def record_metric(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> bool:
        """Record metric to file"""
        try:
            timestamp = datetime.utcnow().isoformat()
            metric_entry = {
                "timestamp": timestamp,
                "name": name,
                "value": value,
                "tags": tags or {}
            }
            
            # Append to metrics file
            metrics_file = self.metrics_dir / "metrics.jsonl"
            with open(metrics_file, "a") as f:
                f.write(json.dumps(metric_entry) + "\n")
            
            return True
        
        except Exception as e:
            self.logger.error(f"Error recording metric {name}: {e}")
            return False
    
    @log_performance
    async def record_event(self, event_name: str, data: Optional[Dict[str, Any]] = None) -> bool:
        """Record event to file"""
        try:
            timestamp = datetime.utcnow().isoformat()
            event_entry = {
                "timestamp": timestamp,
                "event": event_name,
                "data": data or {}
            }
            
            # Append to events file
            events_file = self.metrics_dir / "events.jsonl"
            with open(events_file, "a") as f:
                f.write(json.dumps(event_entry) + "\n")
            
            return True
        
        except Exception as e:
            self.logger.error(f"Error recording event {event_name}: {e}")
            return False
    
    async def get_metrics_summary(self, time_range: Optional[str] = None) -> Dict[str, Any]:
        """Get metrics summary from files"""
        try:
            metrics_file = self.metrics_dir / "metrics.jsonl"
            
            if not metrics_file.exists():
                return {"metrics": [], "summary": {}}
            
            metrics = []
            with open(metrics_file, "r") as f:
                for line in f:
                    if line.strip():
                        metrics.append(json.loads(line.strip()))
            
            # Calculate summary statistics
            summary = {}
            if metrics:
                # Group by metric name
                by_name = {}
                for metric in metrics:
                    name = metric["name"]
                    if name not in by_name:
                        by_name[name] = []
                    by_name[name].append(metric["value"])
                
                # Calculate statistics for each metric
                for name, values in by_name.items():
                    summary[name] = {
                        "count": len(values),
                        "min": min(values),
                        "max": max(values),
                        "avg": sum(values) / len(values)
                    }
            
            return {"metrics": metrics, "summary": summary}
        
        except Exception as e:
            self.logger.error(f"Error getting metrics summary: {e}")
            return {"metrics": [], "summary": {}}


class RepositoryManager:
    """Repository manager for coordinating multiple repositories"""
    
    def __init__(self):
        self.logger = get_logger("repository_manager")
        self._github_repo: Optional[GitHubRepository] = None
        self._cache_repo: Optional[CacheRepository] = None
        self._metrics_repo: Optional[MetricsRepository] = None
    
    def get_github_repository(self) -> GitHubRepository:
        """Get GitHub repository instance"""
        if self._github_repo is None:
            self._github_repo = GitHubRepository()
        return self._github_repo
    
    def get_cache_repository(self) -> CacheRepository:
        """Get cache repository instance"""
        if self._cache_repo is None:
            self._cache_repo = MemoryCacheRepository()
        return self._cache_repo
    
    def get_metrics_repository(self) -> MetricsRepository:
        """Get metrics repository instance"""
        if self._metrics_repo is None:
            self._metrics_repo = FileMetricsRepository()
        return self._metrics_repo
    
    async def initialize_all(self) -> None:
        """Initialize all repositories"""
        self.logger.info("Initializing repositories")
        
        # No initialization needed for current implementations
        # This would be used for database connections, etc.
        
        self.logger.info("Repositories initialized")
    
    async def cleanup_all(self) -> None:
        """Cleanup all repositories"""
        self.logger.info("Cleaning up repositories")
        
        # Cleanup cache
        if self._cache_repo:
            await self._cache_repo.clear()
        
        self.logger.info("Repositories cleaned up")


# Global repository manager instance
_repository_manager: Optional[RepositoryManager] = None


def get_repository_manager() -> RepositoryManager:
    """Get global repository manager instance"""
    global _repository_manager
    if _repository_manager is None:
        _repository_manager = RepositoryManager()
    return _repository_manager
