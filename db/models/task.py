import uuid
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    Interval,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from db.models.task_run import TaskRun
    from db.models.user import User


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint(
            "type IN ('one-time', 'interval', 'recurring')",
            name="ck_tasks_type",
        ),
        CheckConstraint(
            "(type = 'many-time' AND remaining_runs IS NOT NULL AND remaining_runs >= 0)"
            " OR (type <> 'many-time' AND (remaining_runs IS NULL OR remaining_runs = 1))",
            name="ck_tasks_remaining_runs",
        ),
    )

    task_id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        index=True,
    )
    type: Mapped[str] = mapped_column(String(16))
    name: Mapped[str] = mapped_column(Text, unique=False)
    comment: Mapped[str | None] = mapped_column(Text)
    interval: Mapped[timedelta | None] = mapped_column(Interval, nullable=True)
    remaining_runs: Mapped[int | None] = mapped_column(Integer)
    rrule: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    lease_token: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, index=True, default=None
    )
    lease_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    reminder_attempts: Mapped[int] = mapped_column(default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="tasks")
    runs: Mapped[list["TaskRun"]] = relationship(
        back_populates="task",
        cascade="all, delete",
        passive_deletes=True,
    )
