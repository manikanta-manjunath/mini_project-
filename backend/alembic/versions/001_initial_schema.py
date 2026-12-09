"""Initial schema for predictions and model_versions.

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-23 18:30:00.000000

"""
from typing import Sequence, Union
from alembic import context, op
import sqlalchemy as sa

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists_with_columns(table_name: str, expected_columns: set[str]) -> bool:
    if context.is_offline_mode():
        return False
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table_name):
        return False
    actual_columns = {column["name"] for column in inspector.get_columns(table_name)}
    if not expected_columns.issubset(actual_columns):
        raise RuntimeError(f"Existing table {table_name} does not match the initial schema.")
    return True


def _ensure_index(table_name: str, index_name: str, columns: list[str]) -> None:
    if context.is_offline_mode():
        op.create_index(index_name, table_name, columns, unique=False)
        return
    indexes = {
        index["name"]: tuple(index["column_names"])
        for index in sa.inspect(op.get_bind()).get_indexes(table_name)
    }
    if index_name in indexes:
        if indexes[index_name] != tuple(columns):
            raise RuntimeError(f"Existing index {index_name} does not match the initial schema.")
        return
    op.create_index(index_name, table_name, columns, unique=False)


def upgrade() -> None:
    predictions_columns = {
        "id", "created_at", "metal", "model_version", "inputs_json",
        "predicted_recovery_pct", "status", "warnings_json",
    }
    if not _table_exists_with_columns("predictions", predictions_columns):
        op.create_table(
            "predictions",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("metal", sa.String(length=10), nullable=False),
            sa.Column("model_version", sa.String(length=50), nullable=False),
            sa.Column("inputs_json", sa.Text(), nullable=False),
            sa.Column("predicted_recovery_pct", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("warnings_json", sa.Text(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    _ensure_index("predictions", "ix_predictions_id", ["id"])
    _ensure_index("predictions", "ix_predictions_created_at", ["created_at"])
    _ensure_index("predictions", "ix_predictions_metal", ["metal"])
    _ensure_index("predictions", "ix_predictions_model_version", ["model_version"])

    model_versions_columns = {
        "version_id", "metal", "algorithm", "artifact_path", "checksum_sha256",
        "manifest_json", "is_active", "created_at",
    }
    if not _table_exists_with_columns("model_versions", model_versions_columns):
        op.create_table(
            "model_versions",
            sa.Column("version_id", sa.String(length=50), nullable=False),
            sa.Column("metal", sa.String(length=10), nullable=False),
            sa.Column("algorithm", sa.String(length=100), nullable=False),
            sa.Column("artifact_path", sa.String(length=255), nullable=False),
            sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
            sa.Column("manifest_json", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("version_id"),
        )
    _ensure_index("model_versions", "ix_model_versions_version_id", ["version_id"])
    _ensure_index("model_versions", "ix_model_versions_metal", ["metal"])


def downgrade() -> None:
    op.drop_index(op.f("ix_model_versions_metal"), table_name="model_versions")
    op.drop_index(op.f("ix_model_versions_version_id"), table_name="model_versions")
    op.drop_table("model_versions")

    op.drop_index(op.f("ix_predictions_model_version"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_metal"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_created_at"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_id"), table_name="predictions")
    op.drop_table("predictions")
