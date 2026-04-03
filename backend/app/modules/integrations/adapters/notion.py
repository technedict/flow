from app.modules.integrations.adapters.base import IntegrationAdapter


class NotionAdapter(IntegrationAdapter):
    """Notion integration adapter.

    Requires config: {"api_key": "ntn_...", "database_id": "..."}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        # TODO: Create Notion page in database
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        # TODO: Update Notion page status property
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "api_key" in config and "database_id" in config
