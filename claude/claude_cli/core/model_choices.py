"""Advertise current choices while accepting exact IDs from earlier CLI releases."""

import click

from . import output


class ModelChoice(click.Choice):
    def __init__(self, published, legacy):
        super().__init__(published)
        self.legacy = legacy

    def convert(self, value, param, ctx):
        if isinstance(value, str) and value in self.legacy:
            return value
        return super().convert(value, param, ctx)


CHAT_MODELS_CHOICE = ModelChoice(
    output.CHAT_MODELS,
    {
        "claude-sonnet-4-5-20250929",
        "claude-opus-4-1-20250805",
        "claude-sonnet-4-20250514",
        "claude-opus-4-20250514",
        "claude-3-7-sonnet-20250219",
        "claude-3-5-sonnet-20241022",
        "claude-3-5-haiku-20241022",
        "claude-3-5-sonnet-20240620",
        "claude-3-haiku-20240307",
        "claude-3-sonnet-20240229",
    },
)

MESSAGES_MODELS_CHOICE = ModelChoice(
    output.MESSAGES_MODELS, CHAT_MODELS_CHOICE.legacy | {"grok-3", "grok-4"}
)

COUNT_TOKENS_MODELS_CHOICE = ModelChoice(output.COUNT_TOKENS_MODELS, CHAT_MODELS_CHOICE.legacy)
