import logging


def setup_logging(debug: bool) -> None:
    """Basic app-wide logging setup (like configuring winston/pino once at startup).

    Anywhere in the app:  logger = logging.getLogger(__name__); logger.info("...")
    """
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s %(levelname)-5s %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    # SQLAlchemy's echo=True attaches its own handler to this logger and prints SQL itself.
    # Stop those records also bubbling up to the root handler, or every query is printed twice.
    logging.getLogger("sqlalchemy.engine.Engine").propagate = False
