"""Centralized logging configuration for the application"""
import logging
import sys
from pathlib import Path


def setup_logging(log_level=logging.DEBUG, log_file=None): # Changed default log_level to DEBUG
    """
    Configure application-wide logging with emoji support
    
    Args:
        log_level: Logging level (default: DEBUG)
        log_file: Optional file path to save logs
    
    Returns:
        logging.Logger: Configured root logger
    """
    
    # Fix Windows console encoding for emoji support
    if sys.platform == "win32":
        try:
            # Set UTF-8 encoding for Windows console
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except AttributeError:
            # Python < 3.7 fallback
            import codecs
            sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
            sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    
    # Create handlers list
    handlers = []
    
    # Console handler with formatting
    console_handler = logging.StreamHandler(sys.stdout)
    # console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    handlers.append(console_handler)
    
    # Optional file handler (no emojis in file logs for compatibility)
    if log_file:
        # Create log directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True  # Override any existing configuration
    )
    
    logger = logging.getLogger(__name__)
    logger.info("✅ Logging system initialized")
    
    return logging.getLogger()


# Create a singleton logger instance that can be imported anywhere
def get_logger(name=None):
    """
    Get a logger instance for a specific module
    
    Args:
        name: Logger name (typically __name__ of the calling module)
    
    Returns:
        logging.Logger: Logger instance
    
    Example:
        from logging_config import get_logger
        logger = get_logger(__name__)
        logger.info("✅ Operation successful")
    """
    return logging.getLogger(name)
