from app.modules.integrations.adapters.base import IntegrationAdapter


class SlackAdapter(IntegrationAdapter):
    """Slack integration adapter.

    Requires config: {"bot_token": "xoxb-...", "channel_id": "C..."}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        # TODO: Send Slack message to channel
        # channel = config.get("channel_id")
        # token = config.get("bot_token")
        # await self._post_message(token, channel, f"New task: {task_data['title']}")
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "bot_token" in config and "channel_id" in config
