"""Use the verifier's existing transaction, including for baseline adoption."""
from alembic import context

context.configure(connection=context.config.attributes["connection"],
                  version_table_schema="dashboard")
context.run_migrations()
