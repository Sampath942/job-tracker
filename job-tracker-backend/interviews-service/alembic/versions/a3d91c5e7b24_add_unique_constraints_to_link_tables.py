"""add unique constraints to interview link tables

Revision ID: a3d91c5e7b24
Revises: ed0d34e09a2e
Create Date: 2026-12-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a3d91c5e7b24'
down_revision: Union[str, Sequence[str], None] = 'ed0d34e09a2e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Existing duplicate links would make the constraints fail, so keep only
    # the oldest row of each pair. The downgrade does not bring them back.
    op.execute(
        """
        DELETE FROM interviewfocusarea AS duplicate
        USING interviewfocusarea AS original
        WHERE duplicate.interview_id = original.interview_id
          AND duplicate.focusarea_id = original.focusarea_id
          AND duplicate.id > original.id
        """
    )
    op.execute(
        """
        DELETE FROM interviewroletype AS duplicate
        USING interviewroletype AS original
        WHERE duplicate.interview_id = original.interview_id
          AND duplicate.roletype_id = original.roletype_id
          AND duplicate.id > original.id
        """
    )

    op.create_unique_constraint(
        'uq_interviewfocusarea_interview_id_focusarea_id',
        'interviewfocusarea',
        ['interview_id', 'focusarea_id'],
    )
    op.create_unique_constraint(
        'uq_interviewroletype_interview_id_roletype_id',
        'interviewroletype',
        ['interview_id', 'roletype_id'],
    )

    # The indexes behind the constraints start with interview_id, so they
    # replace these.
    op.drop_index(op.f('ix_interviewfocusarea_interview_id'), table_name='interviewfocusarea')
    op.drop_index(op.f('ix_interviewroletype_interview_id'), table_name='interviewroletype')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_index(op.f('ix_interviewroletype_interview_id'), 'interviewroletype', ['interview_id'], unique=False)
    op.create_index(op.f('ix_interviewfocusarea_interview_id'), 'interviewfocusarea', ['interview_id'], unique=False)
    op.drop_constraint('uq_interviewroletype_interview_id_roletype_id', 'interviewroletype', type_='unique')
    op.drop_constraint('uq_interviewfocusarea_interview_id_focusarea_id', 'interviewfocusarea', type_='unique')
