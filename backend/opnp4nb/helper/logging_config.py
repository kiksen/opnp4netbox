import logging
import sys
from logging import LogRecord, StreamHandler
from logging.handlers import RotatingFileHandler

from rfc5424logging import Rfc5424SysLogHandler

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

    # handler_db = db_log_handler(db)
    # handler_db.setFormatter(generic_formatter)
    # handler_db.setLevel(config.LOG.console_level)
    # logger.handlers.append(handler_db)

    if config.LOG.syslog_enable:
        # https://rfc5424-logging-handler.readthedocs.io/en/latest/basics.html
        handler_syslog = Rfc5424SysLogHandler(
            address=(config.LOG.syslog_server, config.LOG.syslog_port)
        )
        handler_syslog.setLevel(config.LOG.syslog_level)
        logger.handlers.append(handler_syslog)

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
