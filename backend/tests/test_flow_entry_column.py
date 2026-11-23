"""
The column flow_entry.work is a VARCHAR. SQLite (tests) does not check the length,
MySQL does ("Data too long for column 'work'"), so check the limit here.
"""

from opnp4nb import constants as C
from opnp4nb.models import database_models as D


def test_work_column_is_longer_than_every_work_name() -> None:
    column_length = D.FlowEntry.__table__.c.work.type.length
    longest = max(len(work.value) for work in C.PnpWork)

    assert column_length == 50  # the migration c3a8f5d17b94 sets the same length
    assert longest <= column_length
