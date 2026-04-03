import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('app.log')
    ]
)

logger = logging.getLogger(__name__)

# Example usage
if __name__ == '__main__':
    logger.info('Logging is set up and ready to go!')
    logger.debug('This is a debug message')
    logger.warning('This is a warning message')
