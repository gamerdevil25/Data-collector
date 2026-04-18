from __future__ import annotations

from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

try:
    import requests
except Exception:
    requests = None


def can_fetch(url: str, user_agent: str, timeout: int = 10) -> bool:
    if requests is None:
        return False
    try:
        robots_url = urljoin(url, "/robots.txt")
        parser = RobotFileParser()
        response = requests.get(robots_url, timeout=timeout, headers={"User-Agent": user_agent})
        if response.status_code >= 400:
            return True
        parser.parse(response.text.splitlines())
        return parser.can_fetch(user_agent, url)
    except Exception:
        return False
