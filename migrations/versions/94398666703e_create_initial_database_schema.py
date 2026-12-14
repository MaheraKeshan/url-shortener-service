"""Initial database schema."""

from alembic import op
import sqlalchemy as sa

revision = "94398666703e"
down_revision = None
branch_labels = None
depends_on = None


def table_exists(name):
    return name in sa.inspect(op.get_bind()).get_table_names()


def index_exists(table, name):
    return any(
        index["name"] == name
        for index in sa.inspect(op.get_bind()).get_indexes(table)
    )


def create_indexes():
    indexes = [
        ("users", "ix_users_email", ["email"], True),
        ("short_links", "ix_short_links_code", ["code"], True),
        ("short_links", "ix_short_links_owner_id", ["owner_id"], False),
        (
            "short_links",
            "ix_short_links_owner_created",
            ["owner_id", "created_at"],
            False,
        ),
    ]

    for table, name, columns, unique in indexes:
        if not index_exists(table, name):
            op.create_index(name, table, columns, unique=unique)


def upgrade():
    if not table_exists("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("hashed_password", sa.String(255), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not table_exists("short_links"):
        op.create_table(
            "short_links",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(32), nullable=False),
            sa.Column("original_url", sa.String(2048), nullable=False),
            sa.Column("owner_id", sa.String(36), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("hit_count", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(
                ["owner_id"],
                ["users.id"],
                name="fk_short_links_owner_id_users",
                ondelete="CASCADE",
            ),
        )
    else:
        inspector = sa.inspect(op.get_bind())
        columns = {
            column["name"]: column
            for column in inspector.get_columns("short_links")
        }

        if "owner_id" not in columns:
            raise RuntimeError("short_links.owner_id is missing.")

        orphan_count = op.get_bind().execute(
            sa.text("""
                SELECT COUNT(*)
                FROM short_links AS links
                LEFT JOIN users ON users.id = links.owner_id
                WHERE users.id IS NULL
            """)
        ).scalar_one()

        if orphan_count:
            raise RuntimeError(
                f"Migration stopped: {orphan_count} orphaned short links."
            )

        foreign_keys = inspector.get_foreign_keys("short_links")
        has_owner_fk = any(
            fk["constrained_columns"] == ["owner_id"]
            and fk["referred_table"] == "users"
            and fk["referred_columns"] == ["id"]
            for fk in foreign_keys
        )

        owner_type = columns["owner_id"]["type"]
        owner_length = getattr(owner_type, "length", None)

        if owner_length != 36 or not has_owner_fk:
            with op.batch_alter_table("short_links") as batch:
                if owner_length != 36:
                    batch.alter_column(
                        "owner_id",
                        existing_type=owner_type,
                        type_=sa.String(36),
                        existing_nullable=False,
                    )

                if not has_owner_fk:
                    batch.create_foreign_key(
                        "fk_short_links_owner_id_users",
                        "users",
                        ["owner_id"],
                        ["id"],
                        ondelete="CASCADE",
                    )

    create_indexes()


def downgrade():
    if table_exists("short_links"):
        op.drop_table("short_links")

    if table_exists("users"):
        op.drop_table("users")
