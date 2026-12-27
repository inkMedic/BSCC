"""Record ranked community campaign runs."""
from alembic import op
import sqlalchemy as sa

revision = '0008'
down_revision = '0007'


def upgrade():
    op.create_table(
        'solo_runs',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('board', sa.String(64), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('request_id', sa.String(36), nullable=False),
        sa.Column('score', sa.BigInteger(), nullable=False),
        sa.Column('lower_is_better', sa.Boolean(), nullable=False),
        sa.Column('result', sa.JSON(), nullable=False),
        sa.UniqueConstraint('user_id', 'request_id'),
    )
    op.create_index('ix_solo_runs_board_id', 'solo_runs', ['board', 'id'])


def downgrade():
    op.drop_table('solo_runs')
