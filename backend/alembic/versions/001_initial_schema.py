"""Initial CareerPath AI schema for Neon PostgreSQL.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-02 18:25:00
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "career_paths",
        sa.Column("id", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(length=60), nullable=False),
        sa.Column("required_skills", sa.JSON(), nullable=False),
        sa.Column("career_info", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_career_paths_category", "career_paths", ["category"], unique=False)
    op.create_index("ix_career_paths_title", "career_paths", ["title"], unique=True)

    op.create_table(
        "student_profiles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("student_name", sa.String(length=120), nullable=False),
        sa.Column("engineering_branch", sa.String(length=120), nullable=False),
        sa.Column("academic_year", sa.String(length=40), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("career_goal", sa.String(length=120), nullable=False),
        sa.Column("experience_level", sa.String(length=60), nullable=False),
        sa.Column("known_languages", sa.JSON(), nullable=False),
        sa.Column("technical_skill_level", sa.String(length=60), nullable=False),
        sa.Column("preferred_language", sa.String(length=80), nullable=True),
        sa.Column("weekly_learning_hours", sa.Integer(), nullable=False),
        sa.Column("interests", sa.JSON(), nullable=False),
        sa.Column("current_challenges", sa.Text(), nullable=True),
        sa.Column("learning_approach", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_student_profiles_user_id", "student_profiles", ["user_id"], unique=True)

    op.create_table(
        "roadmaps",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("career_path_id", sa.String(length=80), nullable=False),
        sa.Column("roadmap_json", sa.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("modification_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["career_path_id"], ["career_paths.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_roadmaps_career_path_id", "roadmaps", ["career_path_id"], unique=False)
    op.create_index("ix_roadmaps_user_id", "roadmaps", ["user_id"], unique=False)
    op.create_index("ix_roadmaps_user_status", "roadmaps", ["user_id", "status"], unique=False)
    op.create_index("ix_roadmaps_user_version", "roadmaps", ["user_id", "version"], unique=False)

    op.create_table(
        "roadmap_progress",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("roadmap_id", sa.String(length=36), nullable=False),
        sa.Column("milestone_id", sa.String(length=120), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["roadmap_id"], ["roadmaps.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "roadmap_id",
            "milestone_id",
            name="uq_roadmap_progress_user_roadmap_milestone",
        ),
    )
    op.create_index("ix_roadmap_progress_roadmap_id", "roadmap_progress", ["roadmap_id"], unique=False)
    op.create_index("ix_roadmap_progress_user_id", "roadmap_progress", ["user_id"], unique=False)

    op.create_table(
        "saved_projects",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("project_key", sa.String(length=160), nullable=False),
        sa.Column("project_json", sa.JSON(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "project_key", name="uq_saved_projects_user_project_key"),
    )
    op.create_index("ix_saved_projects_user_id", "saved_projects", ["user_id"], unique=False)

    op.create_table(
        "chat_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("conversation_id", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_history_user_id", "chat_history", ["user_id"], unique=False)
    op.create_index(
        "ix_chat_history_user_conv_created",
        "chat_history",
        ["user_id", "conversation_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_chat_history_user_conv_created", table_name="chat_history")
    op.drop_index("ix_chat_history_user_id", table_name="chat_history")
    op.drop_table("chat_history")

    op.drop_index("ix_saved_projects_user_id", table_name="saved_projects")
    op.drop_table("saved_projects")

    op.drop_index("ix_roadmap_progress_user_id", table_name="roadmap_progress")
    op.drop_index("ix_roadmap_progress_roadmap_id", table_name="roadmap_progress")
    op.drop_table("roadmap_progress")

    op.drop_index("ix_roadmaps_user_version", table_name="roadmaps")
    op.drop_index("ix_roadmaps_user_status", table_name="roadmaps")
    op.drop_index("ix_roadmaps_user_id", table_name="roadmaps")
    op.drop_index("ix_roadmaps_career_path_id", table_name="roadmaps")
    op.drop_table("roadmaps")

    op.drop_index("ix_student_profiles_user_id", table_name="student_profiles")
    op.drop_table("student_profiles")

    op.drop_index("ix_career_paths_title", table_name="career_paths")
    op.drop_index("ix_career_paths_category", table_name="career_paths")
    op.drop_table("career_paths")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
