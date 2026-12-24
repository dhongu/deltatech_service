# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Give a unit to the cycles saved without one, before the unit becomes required (SERVICECYCLE-001).

    Such a cycle could not compute an invoice date. It becomes monthly and is listed in the log,
    so that the consultant can check it.
    """
    if not version:
        return
    cr.execute("UPDATE service_cycle SET unit = 'month' WHERE unit IS NULL RETURNING id")
    ids = [row[0] for row in cr.fetchall()]
    if ids:
        _logger.info("service.cycle without unit of measure set to Month, please check: ids %s", ids)
