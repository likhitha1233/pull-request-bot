"""
Production-ready application entry point with clean architecture
"""

import asyncio
import signal
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import logging

# Add bot directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from bot.config import BotConfig, ConfigurationError
from bot.environment import get_env_manager, validate_environment
from bot.logging_system import get_logger, setup_logging
from bot.error_handling import ErrorHandler, handle_error
from bot.monitoring import get_metrics_collector, cleanup_monitoring
from bot.reviewer import main as bot_main


class Application:
    """Main application class with clean architecture"""
    
    def __init__(self):
        self.config: Optional[BotConfig] = None
        self.logger: Optional[logging.Logger] = None
        self.error_handler: Optional[ErrorHandler] = None
        self.metrics_collector = None
        self.shutdown_event = asyncio.Event()
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum}, initiating graceful shutdown")
        self.shutdown_event.set()
    
    async def initialize(self) -> None:
        """Initialize application components"""
        try:
            # Load and validate environment
            self._load_environment()
            
            # Load configuration
            self._load_configuration()
            
            # Setup logging
            self._setup_logging()
            
            # Setup error handling
            self._setup_error_handling()
            
            # Setup monitoring
            self._setup_monitoring()
            
            self.logger.info("Application initialized successfully")
            
        except Exception as e:
            self._handle_initialization_error(e)
            raise
    
    def _load_environment(self) -> None:
        """Load and validate environment variables"""
        env_manager = get_env_manager()
        
        # Validate all environment variables
        validation_errors = validate_environment()
        if validation_errors:
            error_messages = []
            for var_name, errors in validation_errors.items():
                error_messages.extend([f"{var_name}: {error}" for error in errors])
            
            raise ConfigurationError(
                f"Environment validation failed: {'; '.join(error_messages)}"
            )
        
        # Load environment file if specified
        env_file = os.getenv("ENV_FILE")
        if env_file and os.path.exists(env_file):
            env_manager._load_env_file(env_file)
    
    def _load_configuration(self) -> None:
        """Load application configuration"""
        try:
            config_file = os.getenv("CONFIG_FILE", ".github/pr-bot-config.yml")
            if os.path.exists(config_file):
                self.config = BotConfig.from_file(config_file)
            else:
                self.config = BotConfig()
            
            self.logger = get_logger("application")
            
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}") from e
    
    def _setup_logging(self) -> None:
        """Setup logging system"""
        self.logger = setup_logging(
            level=self.config.logging.level,
            format_type=self.config.logging.format,
            file_path=self.config.logging.file_path
        )
        
        self.logger.info(f"Logging configured with level: {self.config.logging.level.value}")
    
    def _setup_error_handling(self) -> None:
        """Setup error handling system"""
        self.error_handler = ErrorHandler(self.logger)
        self.logger.info("Error handling system initialized")
    
    def _setup_monitoring(self) -> None:
        """Setup monitoring system"""
        if self.config.monitoring.enabled:
            self.metrics_collector = get_metrics_collector()
            self.logger.info("Monitoring system initialized")
    
    def _handle_initialization_error(self, error: Exception):
        """Handle initialization errors"""
        # Setup basic logging for error reporting
        basic_logger = logging.getLogger("application_init")
        basic_logger.addHandler(logging.StreamHandler(sys.stderr))
        basic_logger.setLevel(logging.ERROR)
        
        basic_logger.error(f"Application initialization failed: {error}")
        basic_logger.error(f"Error type: {type(error).__name__}")
        basic_logger.error(f"Error details: {str(error)}")
    
    async def run(self) -> int:
        """Run the application"""
        try:
            self.logger.info("Starting Pull Request Bot application")
            
            # Run the main bot logic
            exit_code = await self._run_bot_logic()
            
            self.logger.info(f"Application finished with exit code: {exit_code}")
            return exit_code
            
        except Exception as e:
            self.logger.error(f"Application error: {e}")
            handle_error(e, {"component": "application"}, reraise=False)
            return 1
    
    async def _run_bot_logic(self) -> int:
        """Run the main bot logic"""
        try:
            # Run the bot with error handling
            loop = asyncio.get_event_loop()
            
            # Create a task for the bot main function
            bot_task = loop.create_task(
                asyncio.to_thread(bot_main)
            )
            
            # Wait for either bot completion or shutdown signal
            done, pending = await asyncio.wait(
                [bot_task],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            # Cancel pending tasks if shutdown was requested
            if self.shutdown_event.is_set():
                for task in pending:
                    task.cancel()
                self.logger.info("Bot execution cancelled due to shutdown signal")
                return 130  # Standard exit code for termination
            
            # Get result from completed task
            bot_task = done.pop()
            return bot_task.result()
            
        except Exception as e:
            self.logger.error(f"Bot execution error: {e}")
            handle_error(e, {"component": "bot_logic"}, reraise=False)
            return 1
    
    async def shutdown(self) -> None:
        """Graceful shutdown of application components"""
        try:
            self.logger.info("Starting graceful shutdown")
            
            # Cleanup monitoring
            if self.metrics_collector:
                cleanup_monitoring()
            
            # Export metrics if configured
            if self.config and self.config.monitoring.export_enabled:
                await self._export_metrics()
            
            self.logger.info("Application shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")
    
    async def _export_metrics(self) -> None:
        """Export application metrics"""
        try:
            if self.metrics_collector:
                metrics_dir = Path(self.config.monitoring.export_dir)
                metrics_dir.mkdir(parents=True, exist_ok=True)
                
                timestamp = self.config.started_at.strftime("%Y%m%d_%H%M%S")
                metrics_file = metrics_dir / f"metrics_{timestamp}.json"
                
                self.metrics_collector.export_metrics(str(metrics_file))
                self.logger.info(f"Metrics exported to {metrics_file}")
        
        except Exception as e:
            self.logger.error(f"Failed to export metrics: {e}")


class ApplicationRunner:
    """Application runner with proper lifecycle management"""
    
    def __init__(self):
        self.app: Optional[Application] = None
    
    async def run(self) -> int:
        """Run the application with proper lifecycle management"""
        self.app = Application()
        
        try:
            # Initialize application
            await self.app.initialize()
            
            # Run application
            exit_code = await self.app.run()
            
            return exit_code
            
        except KeyboardInterrupt:
            if self.app.logger:
                self.app.logger.info("Application interrupted by user")
            return 130
        except Exception as e:
            if self.app.logger:
                self.app.logger.error(f"Application failed: {e}")
            else:
                print(f"Application failed: {e}")
            return 1
        finally:
            # Cleanup
            if self.app:
                await self.app.shutdown()


# CLI entry point
def main() -> int:
    """Main entry point for the application"""
    try:
        # Check if running in test mode
        if os.getenv("TEST_MODE") == "true":
            return run_test_mode()
        
        # Run the application
        runner = ApplicationRunner()
        
        # Run in async context
        if sys.platform == "win32":
            # Windows event loop policy
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        return asyncio.run(runner.run())
        
    except Exception as e:
        print(f"Fatal error: {e}")
        return 1


def run_test_mode() -> int:
    """Run in test mode for development and testing"""
    print("Running in test mode")
    
    # Basic validation
    try:
        from bot.environment import validate_environment
        errors = validate_environment()
        
        if errors:
            print("Environment validation errors:")
            for var_name, var_errors in errors.items():
                for error in var_errors:
                    print(f"  {var_name}: {error}")
            return 1
        
        print("Environment validation passed")
        
        # Test configuration loading
        try:
            from bot.config import BotConfig
            config = BotConfig()
            print("Configuration loaded successfully")
        except Exception as e:
            print(f"Configuration error: {e}")
            return 1
        
        # Test logging
        try:
            logger = setup_logging()
            logger.info("Test logging successful")
            print("Logging setup successful")
        except Exception as e:
            print(f"Logging error: {e}")
            return 1
        
        print("Test mode completed successfully")
        return 0
        
    except Exception as e:
        print(f"Test mode error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
