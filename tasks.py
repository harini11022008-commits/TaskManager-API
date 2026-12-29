"""Task CRUD endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, utc_now
from app.schemas import DeleteResponse, TaskCreate, TaskRead, TaskStatus, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _get_task_or_404(db: Session, task_id: int) -> Task:
    """Return the task with the given ID, or raise HTTP 404."""
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found.",
        )
    return task


@router.get(
    "",
    response_model=list[TaskRead],
    summary="List tasks",
    description="Return all tasks. Use the optional status filter to narrow the list.",
)
def list_tasks(
    status_filter: TaskStatus | None = Query(
        default=None,
        alias="status",
        description="Only return tasks with this status.",
    ),
    db: Session = Depends(get_db),
) -> list[Task]:
    """Return all tasks, sorted by ID."""
    statement = select(Task).order_by(Task.id)
    if status_filter is not None:
        statement = statement.where(Task.status == status_filter.value)
    return list(db.scalars(statement).all())


@router.post(
    "",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
    description="Create a new task. The status starts as 'pending'.",
)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> Task:
    """Create a task and return it with HTTP 201."""
    task = Task(
        title=payload.title,
        description=payload.description,
        status=TaskStatus.pending.value,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get(
    "/{task_id}",
    response_model=TaskRead,
    summary="Get one task",
    description="Return the task with the given ID, or HTTP 404 if it does not exist.",
)
def get_task(task_id: int, db: Session = Depends(get_db)) -> Task:
    """Return one task by ID."""
    return _get_task_or_404(db, task_id)


@router.put(
    "/{task_id}",
    response_model=TaskRead,
    summary="Update a task",
    description="Update the title, description and/or status of an existing task.",
)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
) -> Task:
    """Update an existing task and return it."""
    task = _get_task_or_404(db, task_id)
    updates = payload.model_dump(exclude_unset=True)

    if updates:
        for field_name, value in updates.items():
            if field_name == "status":
                value = value.value
            setattr(task, field_name, value)
        task.updated_at = utc_now()
        db.commit()
        db.refresh(task)

    return task


@router.delete(
    "/{task_id}",
    response_model=DeleteResponse,
    summary="Delete a task",
    description="Delete the task with the given ID, or return HTTP 404 if it does not exist.",
)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> DeleteResponse:
    """Delete an existing task."""
    task = _get_task_or_404(db, task_id)
    db.delete(task)
    db.commit()
    return DeleteResponse(detail="Task deleted successfully.", task_id=task_id)
