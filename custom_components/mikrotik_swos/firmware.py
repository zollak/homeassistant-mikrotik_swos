"""Latest-firmware lookup for SwOS, the same way the SwOS web UI does it.

The switch never checks for updates itself: its Upgrade tab is JavaScript that runs in the
browser and asks MikroTik's upgrade server directly. This module does the same request from
Home Assistant, read-only. It never downloads or installs firmware.

What the web UI does (read from the SwOS 2.18 UI, CSS326-24G-2S+):
- model slug = the board name (``brd``) with ``CRS`` replaced by ``CSS``, cut at the first
  ``-``, lowercased: ``CSS326-24G-2S+`` -> ``css326``;
- latest version = ``/swos/<slug>.LATEST``, e.g. ``2.20.1796297227`` (version + build);
  some models live under ``/swos2/<slug>/LATEST`` instead, tried as a fallback;
- changelog = ``/swos/<version>/CHANGELOG`` (or ``/swos2/<slug>/CHANGELOG``).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

import httpx

_LOGGER = logging.getLogger(__name__)

UPGRADE_BASE = "https://upgrade.mikrotik.com"
_VERSION_RE = re.compile(r"^\d+(\.\d+)*$")
# Model families whose upgrade-server slug carries the variant letters (see firmware_slug).
_VARIANT_SLUG_FAMILIES = {"css318"}


@dataclass
class FirmwareInfo:
    latest_version: str  # e.g. "2.20" (build number dropped)
    build: str | None = None  # e.g. "1796297227"
    changelog: str | None = None
    source: str = ""  # URL the version came from


def firmware_slug(model: str) -> str | None:
    """Model slug the upgrade server uses, derived like the SwOS web UI does."""
    model = (model or "").strip()
    if not model:
        return None
    parts = model.replace("CRS", "CSS").split("-")
    slug = parts[0].strip().lower()
    if slug in _VARIANT_SLUG_FAMILIES and len(parts) > 1:
        # The 318 family is listed per variant: the letters of the second part of the
        # board name are appended (CSS318-16G-2S+ -> css318g, CRS318-16P-2S+ -> css318p,
        # CRS318-1Fi-15Fr-2S-OUT -> css318fi). Measured on upgrade.mikrotik.com 2026-12-13:
        # /swos/css318.LATEST is 404, the three variant slugs answer 200 (issue #13).
        suffix = re.sub(r"[^a-z]", "", parts[1].lower())
        if suffix:
            slug += suffix
    return slug or None


def parse_latest(text: str) -> tuple[str, str | None] | None:
    """Split a LATEST answer ("2.20.1796297227") into (version, build)."""
    text = (text or "").strip()
    if not text or not _VERSION_RE.match(text):
        return None
    parts = text.split(".")
    if len(parts) >= 3:
        return ".".join(parts[:-1]), parts[-1]
    return text, None


def _version_tuple(version: str) -> tuple[int, ...] | None:
    version = (version or "").strip()
    if not _VERSION_RE.match(version):
        return None
    return tuple(int(p) for p in version.split("."))


def is_newer(latest: str | None, installed: str | None) -> bool:
    """True when latest is strictly newer than installed; False when either is unknown."""
    a = _version_tuple(latest or "")
    b = _version_tuple(installed or "")
    if a is None or b is None:
        return False
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) > b + (0,) * (width - len(b))


async def _get_text(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        resp = await client.get(url, timeout=15.0, follow_redirects=True)
    except httpx.HTTPError as err:
        _LOGGER.debug("Firmware check %s failed: %s", url, err)
        return None
    if resp.status_code != 200:
        _LOGGER.debug("Firmware check %s: HTTP %s", url, resp.status_code)
        return None
    return resp.text


async def fetch_firmware_info(client: httpx.AsyncClient, model: str) -> FirmwareInfo | None:
    """Ask the upgrade server for the newest SwOS of this model. None if it is not known."""
    slug = firmware_slug(model)
    if slug is None:
        return None
    candidates = [
        (f"{UPGRADE_BASE}/swos/{slug}.LATEST", None),
        (f"{UPGRADE_BASE}/swos2/{slug}/LATEST", f"{UPGRADE_BASE}/swos2/{slug}/CHANGELOG"),
    ]
    for url, changelog_url in candidates:
        text = await _get_text(client, url)
        parsed = parse_latest(text) if text is not None else None
        if parsed is None:
            continue
        version, build = parsed
        if changelog_url is None:
            changelog_url = f"{UPGRADE_BASE}/swos/{version}/CHANGELOG"
        changelog = await _get_text(client, changelog_url)
        return FirmwareInfo(
            latest_version=version,
            build=build,
            changelog=changelog.strip() if changelog else None,
            source=url,
        )
    _LOGGER.debug("No firmware information on the upgrade server for model %r (slug %r)", model, slug)
    return None
