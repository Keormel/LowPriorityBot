import asyncio
import os
from typing import Optional

import paramiko
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv


def load_config() -> dict:
    load_dotenv()
    config = {
        "token": os.getenv("TOKEN"),
        "admin_id": os.getenv("ADMIN_ID"),
        "host": os.getenv("HOST"),
        "port": os.getenv("PORT", "22"),
        "username": os.getenv("USERNAME"),
        "password": os.getenv("PASSWORD"),
    }
    missing = [k for k, v in config.items() if not v and k not in {"password"}]
    if missing:
        raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")
    return config


def run_off_script(
    host: str,
    port: int,
    username: str,
    password: Optional[str],
) -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            look_for_keys=False,
            allow_agent=False,
            timeout=10,
        )
        stdin, stdout, stderr = client.exec_command("/home/moldova/ls/restart.sh")
        exit_status = stdout.channel.recv_exit_status()
        if exit_status != 0:
            error_text = stderr.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(error_text or f"Script exited with status {exit_status}")
    finally:
        client.close()


async def main() -> None:
    config = load_config()
    bot = Bot(token=config["token"])
    dp = Dispatcher()

    admin_id = int(config["admin_id"])

    @dp.message(Command("start"))
    async def start_handler(message: Message) -> None:
        if message.from_user is None or message.from_user.id != admin_id:
            await message.answer("Доступ запрещен")
            return
        await message.answer("Здравствуй админ")

    @dp.message(Command("off"))
    async def off_handler(message: Message) -> None:
        if message.from_user is None or message.from_user.id != admin_id:
            await message.answer("Доступ запрещен")
            return
        try:
            await asyncio.to_thread(
                run_off_script,
                config["host"],
                int(config["port"]),
                config["username"],
                config["password"],
            )
            await message.answer("Скрипт выключения запущен")
        except Exception as exc:
            await message.answer(str(exc))

    @dp.message(Command("stop"))
    async def stop_handler(message: Message) -> None:
        if message.from_user is None or message.from_user.id != admin_id:
            await message.answer("Доступ запрещен")
            return
        try:
            await asyncio.to_thread(
                run_off_script,
                config["host"],
                int(config["port"]),
                config["username"],
                config["password"],
            )
            await message.answer("Скрипт остановки запущен")
        except Exception as exc:
            await message.answer(str(exc))

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
