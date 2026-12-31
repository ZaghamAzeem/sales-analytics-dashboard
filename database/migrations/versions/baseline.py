from pathlib import Path

from alembic import op

revision = "baseline"
down_revision = None


def upgrade():
    sql = Path(__file__).parents[1] / "baseline.sql"
    op.get_bind().exec_driver_sql(sql.read_text())


def downgrade():
    raise RuntimeError("Restore a verified backup to a separate database instead")
