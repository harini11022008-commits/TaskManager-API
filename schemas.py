"""Pydantic schemas for request validation and response serialization."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TaskStatus(str, Enum):
    """Allowed values for the task status field."""

    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"


class TaskCreate(BaseModel):
    """Input data for creating a new task."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        max_length=200,
        description="Short task title. Must not be empty.",
        examples=["Write the project README"],
    )
    description: str = Field(
        default="",
        max_length=2000,
        description="Optional details about the task.",
        examples=["Add setup steps and test commands."],
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        """Strip title spaces and reject empty titles."""
        title = value.strip()
        if not title:
            raise ValueError("Title must not be empty or whitespace.")
        return title

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        """Strip leading and trailing spaces from the description."""
        return value.strip()


class TaskUpdate(BaseModel):
    """Input data for updating an existing task.

    Only the fields that are sent in the request are changed.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        default=None,
        max_length=200,
        description="New task title. Must not be empty.",
        examples=["Write the final project README"],
    )
    description: str | None = Field(
        default=None,
        max_length=2000,
        description="New task description.",
        examples=["Add API examples and CI notes."],
    )
    status: TaskStatus | None = Field(
        default=None,
        description="New task status.",
        examples=["in_progress"],
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        """Strip title spaces and reject empty titles when a title is given."""
        if value is None:
            return value
        title = value.strip()
        if not title:
            raise ValueError("Title must not be empty or whitespace.")
        return title

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        """Strip leading and trailing spaces from the description."""
        if value is None:
            return value
        return value.strip()

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "TaskUpdate":
        """Reject fields that are sent with a null value."""
        for field_name in ("title", "description", "status"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} must not be null.")
        return self


class TaskRead(BaseModel):
    """Task data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime


class DeleteResponse(BaseModel):
    """Response body for a successful delete request."""

    detail: str
    task_id: int
