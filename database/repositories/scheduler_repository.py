
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import SchedulerCheckpoint


class SchedulerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_checkpoint(
        self,
        user_id: int,
        task_type: str = "reminder",
    ) -> SchedulerCheckpoint | None:
        result = await self.session.execute(
            select(SchedulerCheckpoint).where(
                SchedulerCheckpoint.user_id == user_id,
                SchedulerCheckpoint.task_type == task_type,
            )
        )
        return result.scalar_one_or_none()

    async def get_or_create_checkpoint(
        self,
        user_id: int,
        task_type: str = "reminder",
    ) -> SchedulerCheckpoint:
        checkpoint = await self.get_checkpoint(
            user_id=user_id,
            task_type=task_type,
        )

        if checkpoint is None:
            checkpoint = SchedulerCheckpoint(
                user_id=user_id,
                task_type=task_type,
            )
            self.session.add(checkpoint)
            await self.session.flush()

        return checkpoint

    async def update_checkpoint(
        self,
        checkpoint: SchedulerCheckpoint,
        last_run_at: datetime,
        next_due_at: datetime | None = None,
    ) -> None:
        checkpoint.last_run_at = last_run_at
        checkpoint.next_due_at = next_due_at

        await self.session.flush()
