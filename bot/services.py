"""
Production-ready service layer with clean architecture
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from bot.config import get_config
from bot.error_handling import BotError, ProcessingError, ValidationError
from bot.logging_system import get_logger, log_performance, log_context
from bot.monitoring import get_metrics_collector


class ServiceStatus(Enum):
    """Service status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    DISABLED = "disabled"


@dataclass
class ServiceResult:
    """Service operation result"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseService(ABC):
    """Base service class with common functionality"""
    
    def __init__(self, name: str):
        self.name = name
        self.config = get_config()
        self.logger = get_logger(f"service.{name}")
        self.metrics_collector = get_metrics_collector()
        self.status = ServiceStatus.HEALTHY
        self.last_health_check = None
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the service"""
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """Cleanup service resources"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check service health"""
        pass
    
    @log_performance
    async def execute_with_metrics(
        self,
        operation_name: str,
        operation_func,
        *args,
        **kwargs
    ) -> ServiceResult:
        """Execute operation with metrics collection"""
        start_time = datetime.utcnow()
        
        try:
            with log_context(self.logger, service=self.name, operation=operation_name):
                result = await operation_func(*args, **kwargs)
                
                # Record success metrics
                execution_time = (datetime.utcnow() - start_time).total_seconds()
                self.metrics_collector.record_service_operation(
                    service_name=self.name,
                    operation_name=operation_name,
                    success=True,
                    execution_time=execution_time
                )
                
                return ServiceResult(success=True, data=result)
        
        except Exception as e:
            # Record failure metrics
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            self.metrics_collector.record_service_operation(
                service_name=self.name,
                operation_name=operation_name,
                success=False,
                execution_time=execution_time,
                error=str(e)
            )
            
            self.logger.error(f"Service operation failed: {operation_name}", exc_info=True)
            return ServiceResult(success=False, error=str(e))
    
    def update_status(self, status: ServiceStatus):
        """Update service status"""
        old_status = self.status
        self.status = status
        self.last_health_check = datetime.utcnow()
        
        if old_status != status:
            self.logger.info(f"Service status changed: {old_status.value} -> {status.value}")


class GitHubService(BaseService):
    """GitHub API service"""
    
    def __init__(self):
        super().__init__("github")
        self.rate_limiter = None
        self._session = None
    
    async def initialize(self) -> None:
        """Initialize GitHub service"""
        try:
            # Setup rate limiter
            from bot.reviewer import RateLimiter
            self.rate_limiter = RateLimiter(
                max_requests=self.config.github.rate_limit,
                time_window=60
            )
            
            # Setup HTTP session
            import aiohttp
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.config.github.timeout),
                headers=self._get_headers()
            )
            
            self.update_status(ServiceStatus.HEALTHY)
            self.logger.info("GitHub service initialized")
            
        except Exception as e:
            self.update_status(ServiceStatus.UNHEALTHY)
            raise ProcessingError(f"Failed to initialize GitHub service: {e}")
    
    async def cleanup(self) -> None:
        """Cleanup GitHub service resources"""
        if self._session:
            await self._session.close()
        self.update_status(ServiceStatus.DISABLED)
        self.logger.info("GitHub service cleaned up")
    
    async def health_check(self) -> bool:
        """Check GitHub service health"""
        try:
            if not self._session or self._session.closed:
                return False
            
            # Test GitHub API connectivity
            url = f"https://api.github.com/user"
            async with self._session.get(url) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"GitHub health check failed: {e}")
            return False
    
    def _get_headers(self) -> Dict[str, str]:
        """Get GitHub API headers"""
        return {
            "Authorization": f"Bearer {self.config.github.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": self.config.github.api_version
        }
    
    async def get_pull_request(self, pr_number: int) -> Dict[str, Any]:
        """Get pull request details"""
        return await self.execute_with_metrics(
            "get_pull_request",
            self._get_pull_request_impl,
            pr_number
        )
    
    async def _get_pull_request_impl(self, pr_number: int) -> Dict[str, Any]:
        """Implementation of get_pull_request"""
        if not self.rate_limiter:
            raise ProcessingError("Rate limiter not initialized")
        
        # Wait for rate limit
        await asyncio.to_thread(self.rate_limiter.wait_if_needed)
        
        url = f"https://api.github.com/repos/{self.config.github.repository}/pulls/{pr_number}"
        
        async with self._session.get(url) as response:
            if response.status == 200:
                return await response.json()
            elif response.status == 403:
                raise ValidationError("Rate limit exceeded or access forbidden")
            else:
                raise ProcessingError(f"GitHub API error: {response.status}")
    
    async def get_pull_request_files(self, pr_number: int) -> List[str]:
        """Get pull request files"""
        result = await self.execute_with_metrics(
            "get_pull_request_files",
            self._get_pull_request_files_impl,
            pr_number
        )
        return result.data if result.success else []
    
    async def _get_pull_request_files_impl(self, pr_number: int) -> List[str]:
        """Implementation of get_pull_request_files"""
        if not self.rate_limiter:
            raise ProcessingError("Rate limiter not initialized")
        
        # Wait for rate limit
        await asyncio.to_thread(self.rate_limiter.wait_if_needed)
        
        url = f"https://api.github.com/repos/{self.config.github.repository}/pulls/{pr_number}/files"
        
        async with self._session.get(url) as response:
            if response.status == 200:
                files_data = await response.json()
                return [file["filename"] for file in files_data]
            elif response.status == 403:
                raise ValidationError("Rate limit exceeded or access forbidden")
            else:
                raise ProcessingError(f"GitHub API error: {response.status}")
    
    async def post_comment(self, pr_number: int, comment: str) -> bool:
        """Post comment to pull request"""
        result = await self.execute_with_metrics(
            "post_comment",
            self._post_comment_impl,
            pr_number,
            comment
        )
        return result.success
    
    async def _post_comment_impl(self, pr_number: int, comment: str) -> bool:
        """Implementation of post_comment"""
        if not self.rate_limiter:
            raise ProcessingError("Rate limiter not initialized")
        
        # Wait for rate limit
        await asyncio.to_thread(self.rate_limiter.wait_if_needed)
        
        url = f"https://api.github.com/repos/{self.config.github.repository}/issues/{pr_number}/comments"
        
        async with self._session.post(url, json={"body": comment}) as response:
            return response.status == 201


class AnalysisService(BaseService):
    """Code analysis service"""
    
    def __init__(self):
        super().__init__("analysis")
        self.code_quality_scorer = None
        self.diff_summarizer = None
        self.complexity_analyzer = None
    
    async def initialize(self) -> None:
        """Initialize analysis service"""
        try:
            # Initialize ML models if enabled
            if self.config.features.enable_llm_feedback:
                from bot.code_quality_scorer import CodeQualityScorer
                self.code_quality_scorer = CodeQualityScorer()
            
            if self.config.features.enable_diff_summarization:
                from bot.diff_summarizer import DiffSummarizer
                self.diff_summarizer = DiffSummarizer()
            
            if self.config.features.enable_complexity_analysis:
                self.complexity_analyzer = True  # Complexity analyzer is stateless
            
            self.update_status(ServiceStatus.HEALTHY)
            self.logger.info("Analysis service initialized")
            
        except Exception as e:
            self.update_status(ServiceStatus.UNHEALTHY)
            raise ProcessingError(f"Failed to initialize analysis service: {e}")
    
    async def cleanup(self) -> None:
        """Cleanup analysis service resources"""
        if self.code_quality_scorer:
            self.code_quality_scorer.cleanup()
        
        if self.diff_summarizer:
            self.diff_summarizer.cleanup()
        
        self.update_status(ServiceStatus.DISABLED)
        self.logger.info("Analysis service cleaned up")
    
    async def health_check(self) -> bool:
        """Check analysis service health"""
        try:
            # Check if models are loaded
            if self.code_quality_scorer:
                return self.code_quality_scorer.is_loaded()
            return True  # Service is healthy if no models are loaded
            
        except Exception as e:
            self.logger.error(f"Analysis health check failed: {e}")
            return False
    
    async def analyze_code_quality(self, code_text: str) -> float:
        """Analyze code quality"""
        if not self.config.features.enable_llm_feedback:
            return 0.0
        
        result = await self.execute_with_metrics(
            "analyze_code_quality",
            self._analyze_code_quality_impl,
            code_text
        )
        return result.data if result.success else 0.0
    
    async def _analyze_code_quality_impl(self, code_text: str) -> float:
        """Implementation of analyze_code_quality"""
        if not self.code_quality_scorer:
            raise ProcessingError("Code quality scorer not initialized")
        
        return self.code_quality_scorer.score(code_text)
    
    async def summarize_diff(self, code_text: str) -> str:
        """Summarize code diff"""
        if not self.config.features.enable_diff_summarization:
            return ""
        
        result = await self.execute_with_metrics(
            "summarize_diff",
            self._summarize_diff_impl,
            code_text
        )
        return result.data if result.success else ""
    
    async def _summarize_diff_impl(self, code_text: str) -> str:
        """Implementation of summarize_diff"""
        if not self.diff_summarizer:
            raise ProcessingError("Diff summarizer not initialized")
        
        return self.diff_summarizer.summarize(code_text)
    
    async def analyze_complexity(self, file_path: str) -> List[str]:
        """Analyze code complexity"""
        if not self.config.features.enable_complexity_analysis:
            return []
        
        result = await self.execute_with_metrics(
            "analyze_complexity",
            self._analyze_complexity_impl,
            file_path
        )
        return result.data if result.success else []
    
    async def _analyze_complexity_impl(self, file_path: str) -> List[str]:
        """Implementation of analyze_complexity"""
        from bot.code_complexity_checker import analyze_complexity
        return analyze_complexity(file_path)


class NotificationService(BaseService):
    """Notification service"""
    
    def __init__(self):
        super().__init__("notification")
    
    async def initialize(self) -> None:
        """Initialize notification service"""
        try:
            self.update_status(ServiceStatus.HEALTHY)
            self.logger.info("Notification service initialized")
            
        except Exception as e:
            self.update_status(ServiceStatus.UNHEALTHY)
            raise ProcessingError(f"Failed to initialize notification service: {e}")
    
    async def cleanup(self) -> None:
        """Cleanup notification service resources"""
        self.update_status(ServiceStatus.DISABLED)
        self.logger.info("Notification service cleaned up")
    
    async def health_check(self) -> bool:
        """Check notification service health"""
        return True  # Notification service is always healthy
    
    async def send_notification(self, message: str, channel: str = "default") -> bool:
        """Send notification"""
        result = await self.execute_with_metrics(
            "send_notification",
            self._send_notification_impl,
            message,
            channel
        )
        return result.success
    
    async def _send_notification_impl(self, message: str, channel: str) -> bool:
        """Implementation of send_notification"""
        # Implementation depends on notification system
        # This could integrate with Slack, email, etc.
        self.logger.info(f"Notification sent to {channel}: {message[:100]}...")
        return True


class ServiceManager:
    """Service manager for coordinating multiple services"""
    
    def __init__(self):
        self.services: Dict[str, BaseService] = {}
        self.logger = get_logger("service_manager")
    
    def register_service(self, service: BaseService):
        """Register a service"""
        self.services[service.name] = service
        self.logger.info(f"Registered service: {service.name}")
    
    async def initialize_all(self) -> None:
        """Initialize all services"""
        for name, service in self.services.items():
            try:
                await service.initialize()
                self.logger.info(f"Service {name} initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize service {name}: {e}")
                raise
    
    async def cleanup_all(self) -> None:
        """Cleanup all services"""
        for name, service in self.services.items():
            try:
                await service.cleanup()
                self.logger.info(f"Service {name} cleaned up successfully")
            except Exception as e:
                self.logger.error(f"Failed to cleanup service {name}: {e}")
    
    async def health_check_all(self) -> Dict[str, bool]:
        """Health check all services"""
        results = {}
        for name, service in self.services.items():
            try:
                results[name] = await service.health_check()
            except Exception as e:
                self.logger.error(f"Health check failed for service {name}: {e}")
                results[name] = False
        return results
    
    def get_service(self, name: str) -> Optional[BaseService]:
        """Get service by name"""
        return self.services.get(name)
    
    def get_service_status(self) -> Dict[str, ServiceStatus]:
        """Get status of all services"""
        return {name: service.status for name, service in self.services.items()}


# Global service manager instance
_service_manager: Optional[ServiceManager] = None


def get_service_manager() -> ServiceManager:
    """Get global service manager instance"""
    global _service_manager
    if _service_manager is None:
        _service_manager = ServiceManager()
        
        # Register default services
        _service_manager.register_service(GitHubService())
        _service_manager.register_service(AnalysisService())
        _service_manager.register_service(NotificationService())
    
    return _service_manager
