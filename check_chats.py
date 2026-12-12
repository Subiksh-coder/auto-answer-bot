
import os
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()

api_id = int(os.environ["TG_API_ID"])
api_hash = os.environ["TG_API_HASH"]
session = os.environ["TG_SESSION"]

async def main():
    client = TelegramClient(
        StringSession(session),
        api_id,
        api_hash
    )

    try:
        await client.connect()

        if not await client.is_user_authorized():
            print("Session not authorized. Login again.")
            return

        me = await client.get_me()
        print(f"Connected successfully as: {me.first_name}")

        print("\nAvailable P2 groups and bot chats:")

        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            username = (
                getattr(entity, "username", "") or ""
            ).lower()

            if username == "tdsiitmbot":
                print("[BOT FOUND]", dialog.name)

            elif dialog.is_group:
                print("[GROUP]", dialog.name)

    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
