from abc import ABC, abstractmethod


class IntegrationAdapter(ABC):
    """Base class for all integration adapters."""

    @abstractmethod
    async def on_task_created(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def validate_config(self, config: dict) -> bool:
        pass
