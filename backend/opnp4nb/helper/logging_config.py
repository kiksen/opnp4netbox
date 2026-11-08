import logging
import sys
from logging import LogRecord, StreamHandler
from logging.handlers import RotatingFileHandler

from ..config import config

logger = logging.getLogger("opnp4nb")
logger.handlers.clear()
logger.propagate = False


# discharge pnp logs for general log
class NoPnpFilter(logging.Filter):
    def filter(self, record: LogRecord):
        return not record.getMessage().lower().startswith("pnp")


# log only pnp
class PnpFilter(logging.Filter):
    def filter(self, record: LogRecord):
        return record.getMessage().lower().startswith("pnp")


def setup_logging():
    """
    to_file=True -> zusätzlich in Datei 'app.log' schreiben (mit Rotation)
    """

    # idempotent: drop handlers of earlier calls (reload, repeated app starts),
    # otherwise several RotatingFileHandlers fight over the same file
    for old in list(logger.handlers):
        logger.removeHandler(old)
        old.close()

    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    generic_formatter = logging.Formatter(
        # "%(name)s: %(asctime)s | %(levelname)s | %(filename)s:%(lineno)s | %(process)d >>> %(message)s"
        "%(asctime)s %(filename)s:%(lineno)s >>> %(message)s"
    )

    handler_console = StreamHandler(stream=sys.stderr)
    handler_console.setFormatter(generic_formatter)
    handler_console.setLevel(config.LOG.console_level)
    logger.handlers.append(handler_console)

    if config.LOG.to_file:
        # general LOG
        logfile = config.LOG.gen_full_path
        handler_gen = RotatingFileHandler(
            logfile,
            "a",
            config.LOG.gen_size,
            config.LOG.gen_backup_count,
            "utf-8",
        )
        handler_gen.setLevel(config.LOG.gen_level)
        handler_gen.setFormatter(generic_formatter)
        handler_gen.addFilter(NoPnpFilter())
        logger.handlers.append(handler_gen)

        # pnp LOG
        logfile = config.LOG.pnp_full_path
        handler_pnp = RotatingFileHandler(
            logfile,
            "a",
            config.LOG.pnp_size,
            config.LOG.pnp_backup_count,
            "utf-8",
        )

        # pnp_formatter = logging.Formatter(
        #     "%(udi)s: %(asctime)s | %(levelname)s | %(correlator)s:$(urn) >>> %(message)s"
        # )
        handler_pnp.setLevel(config.LOG.pnp_level)
        handler_pnp.addFilter(PnpFilter())
        handler_pnp.setFormatter(generic_formatter)
        logger.handlers.append(handler_pnp)
