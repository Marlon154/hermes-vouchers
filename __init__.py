"""Vouchers, coupons, gift cards and loyalty cards for Hermes Agent."""

from __future__ import annotations

from pathlib import Path


def register(ctx) -> None:
    from . import cli, tools

    for schema, handler in tools.TOOLS:
        ctx.register_tool(name=schema["name"], toolset="vouchers", schema=schema, handler=handler,
                          description=schema["description"], emoji="🎟️")
    ctx.register_cli_command(
        "vouchers", "Voucher reminders and backups", cli.build_parser,
        cli.handler(lambda: ctx.get_config("language")))
    ctx.register_skill("vouchers", Path(__file__).parent / "skills" / "vouchers" / "SKILL.md")
