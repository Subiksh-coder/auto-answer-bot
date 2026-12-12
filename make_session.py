
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import ApiIdInvalidError

async def main():
    api_id = int(input("Telegram API ID: ").strip())
    api_hash = input("Telegram API Hash: ").strip()

    client = TelegramClient(
        StringSession(),
        api_id,
        api_hash
    )

    try:
        phone = input("Phone number (+91...): ").strip()
        await client.start(phone=phone)

        print("\nTelegram login successful!")
        print("\nYour session string:")
        print(client.session.save())

        print("\nKeep this session string private!")

    except ApiIdInvalidError:
        print("\nERROR: Invalid API ID or API Hash.")
        print("Check your credentials at https://my.telegram.org")

    except Exception as e:
        print(f"\nLogin failed: {type(e).__name__}: {e}")

    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
