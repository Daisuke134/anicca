"""Compatibility for clients that can only display a nonempty chat reply."""
import os

from .duet import select, simulation_prompt


_RECEIPTS = {
    'ja': '既読', 'en': 'Read', 'es': 'Leído', 'fr': 'Lu', 'de': 'Gelesen', 'pt-BR': 'Lido',
}


def style_for(context, comedy):
    # Keep this server-only. The time zone is a legacy shape hint, not authentication.
    if (os.environ.get('MANAGER_LEGACY_CHAT_FORECAST') != '1'
            or 'intervention_channel' in context or 'duet_style' in context
            or not isinstance(context.get('lang'), str) or context['lang'] not in _RECEIPTS):
        return None
    if comedy is not None:
        return 'comic'
    zone = context.get('time_zone')
    if 'comedy_format' not in context and isinstance(zone, str) and zone.strip():
        return 'auto'
    return None


def instructions(style):
    return ('\nFor this one typed turn, return only the forecast JSON. Apply the '
            'preceding language and safety rules to both candidate lines. '
            f'Style: {style}. ' + simulation_prompt(style, 'chat'))


def resolve(raw, style, language):
    """Do not expose the plan. An acknowledgment is visible, not actual silence."""
    selected = select(raw, style, 'chat')
    if selected is None:
        return None, False
    choice, line = selected
    if choice == 'pass':
        return _RECEIPTS[language], True
    return line, False
