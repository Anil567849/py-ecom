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
    # SQLAlchemy's echo=True already prints SQL; keep its logger from doubling up at DEBUG level
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
