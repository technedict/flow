from app.modules.integrations.adapters.base import IntegrationAdapter


class GoogleMeetAdapter(IntegrationAdapter):
    """Google Meet integration adapter.

    Requires config: {"credentials": {...}}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        # TODO: Auto-create Meet link when task enters a "Meeting" state
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "credentials" in config
