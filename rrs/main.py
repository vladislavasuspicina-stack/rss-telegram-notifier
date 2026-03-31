from __future__ import annotations

import argparse
from pathlib import Path

from pydantic import ValidationError

from rrs.config import load_config
from rrs.notifier import Notifier
from rrs.parser import RSSParser
from rrs.scheduler import Scheduler
from rrs.service import RSSMonitorService
from rrs.storage import Storage


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rrs",
        description="Poll an RSS feed and notify Telegram about new posts.",
    )
    run_mode = parser.add_mutually_exclusive_group()
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to the .env file. Defaults to .env in the current directory.",
    )
    run_mode.add_argument(
        "--loop",
        action="store_true",
        help="Run forever using the configured polling interval.",
    )
    run_mode.add_argument(
        "--once",
        action="store_true",
        help="Run a single synchronization cycle and exit.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(Path(args.env_file))
    except ValidationError as exc:
        print("Configuration error:")
        print(exc)
        return 1

    storage = Storage(config.database_path)
    storage.initialize()

    parser = RSSParser(
        feed_url=config.rss_feed_url,
        timeout_seconds=config.request_timeout_seconds,
    )
    notifier = Notifier(
        bot_token=config.telegram_bot_token,
        chat_id=config.telegram_chat_id,
        timeout_seconds=config.request_timeout_seconds,
        dry_run=config.dry_run,
    )
    service = RSSMonitorService(parser=parser, storage=storage, notifier=notifier)

    if args.loop:
        scheduler = Scheduler(interval_seconds=config.poll_interval_seconds)
        scheduler.run_forever(service.sync_once)
        return 0

    service.sync_once()
    return 0
