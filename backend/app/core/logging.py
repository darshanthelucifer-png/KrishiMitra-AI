import logging


def configure_logging() -> None:
    """Configure root logging once for the application."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: str) -> logging.Logger:
    """Get a module-level logger with shared formatting."""

    return logging.getLogger(name)
