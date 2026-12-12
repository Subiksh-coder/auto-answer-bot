
import os
import asyncio
import logging

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.sessions import StringSession

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

api_id = int(os.environ["TG_API_ID"])
api_hash = os.environ["TG_API_HASH"]
session = os.environ["TG_SESSION"]

group_name = os.getenv("P2_GROUP_NAME", "").strip()
enable_group = (
    os.getenv("ENABLE_P2_GROUP", "false").lower() == "true"
)

client = TelegramClient(
    StringSession(session),
    api_id,
    api_hash,
    catch_up=True
)

async def main():
    await client.connect()

    if not await client.is_user_authorized():
        raise RuntimeError("Telegram session is not authorized")

    me = await client.get_me()
    logging.info("Connected as %s", me.first_name)

    targets = {}

    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        username = (
            getattr(entity, "username", "") or ""
        ).lower()

        if username == "tdsiitmbot":
            targets[dialog.id] = dialog.name
            logging.info("Found assignment bot")

        if (
            enable_group
            and group_name
            and dialog.is_group
            and dialog.name.strip().casefold()
                == group_name.casefold()
        ):
            targets[dialog.id] = dialog.name
            logging.info("Found approved P2 group")

    if not any(
        "tdsiitmbot" == (
            getattr(d.entity, "username", "") or ""
        ).lower()
        for d in await client.get_dialogs()
    ):
        raise RuntimeError(
            "Bot chat not found. Open @tdsiitmbot and press Start."
        )

    if enable_group and not any(
        name == group_name
        for name in targets.values()
        if name
    ):
        raise RuntimeError("Configured P2 group not found")

    @client.on(events.NewMessage(incoming=True))
    async def on_message(event):
        if event.chat_id in targets:
            logging.info(
                "New message received in %s (ID: %s)",
                targets[event.chat_id],
                event.id
            )

    logging.info("Telegram listener is running")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
