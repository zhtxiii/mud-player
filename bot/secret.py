"""secret.py - the one place the bot's passwords come from: bot/secrets.json, {"<id>": "<password>"}.
The file is not published (copy secrets.example.json); without it the bot does not log in."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'secrets.json')


def secret(name, default=''):
    try:
        with open(PATH, encoding='utf-8') as f:
            return json.load(f).get(name, default)
    except (OSError, ValueError):
        return default
