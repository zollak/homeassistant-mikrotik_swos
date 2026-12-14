"""Tests for the SwOS latest-firmware lookup (firmware.py).

The upgrade-server answers below are the real ones (2026-12-08): /swos/css326.LATEST answered
"2.20.1796297227", /swos2/css326/LATEST the stale "2.18.1751448030", and /swos/2.20/CHANGELOG
the 2.20 notes. No network is used: httpx.MockTransport serves them.

Runnable with `python3 tests/test_firmware_check.py` or pytest.
"""
import asyncio
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_components", "mikrotik_swos"))
import firmware as fw

CHANGELOG_220 = "What's new in v2.20:\n\n*) fixed MDB flush on link down;\n"


def test_slug_like_the_web_ui():
    assert fw.firmware_slug("CSS326-24G-2S+") == "css326"
    assert fw.firmware_slug("CRS304-4XG") == "css304"  # the web UI maps CRS to CSS
    assert fw.firmware_slug("CSS106-1G-4P-1S") == "css106"
    assert fw.firmware_slug("") is None


def test_slug_318_family_carries_the_variant():
    # issue #13; slugs measured on upgrade.mikrotik.com 2026-12-13 (css318 itself is 404)
    assert fw.firmware_slug("CSS318-16G-2S+") == "css318g"
    assert fw.firmware_slug("CRS318-16P-2S+") == "css318p"
    assert fw.firmware_slug("CRS318-1Fi-15Fr-2S-OUT") == "css318fi"
    assert fw.firmware_slug("CSS318") == "css318"  # no variant part: unchanged
    assert fw.firmware_slug("CRS310-1G-5S-4S+") == "css310"  # other families unchanged


def test_parse_latest_drops_build():
    assert fw.parse_latest("2.20.1796297227\n") == ("2.20", "1796297227")
    assert fw.parse_latest("2.20") == ("2.20", None)
    assert fw.parse_latest("<html>not found</html>") is None
    assert fw.parse_latest("") is None


def test_is_newer():
    assert fw.is_newer("2.20", "2.18")
    assert fw.is_newer("2.20", "2.2")  # numeric, not string compare
    assert not fw.is_newer("2.18", "2.20")
    assert not fw.is_newer("2.20", "2.20")
    assert not fw.is_newer("2.20", "")  # unknown installed version: never claim an update
    assert not fw.is_newer(None, "2.18")


def _transport(routes):
    def handler(request):
        body = routes.get(str(request.url))
        return httpx.Response(200, text=body) if body is not None else httpx.Response(404)
    return httpx.MockTransport(handler)


def _fetch(routes, model):
    async def run():
        async with httpx.AsyncClient(transport=_transport(routes)) as client:
            return await fw.fetch_firmware_info(client, model)
    return asyncio.run(run())


def test_fetch_prefers_swos_path_over_stale_swos2():
    routes = {
        "https://upgrade.mikrotik.com/swos/css326.LATEST": "2.20.1796297227\n",
        "https://upgrade.mikrotik.com/swos2/css326/LATEST": "2.18.1751448030\n",
        "https://upgrade.mikrotik.com/swos/2.20/CHANGELOG": CHANGELOG_220,
    }
    info = _fetch(routes, "CSS326-24G-2S+")
    assert info.latest_version == "2.20"
    assert info.build == "1796297227"
    assert info.changelog.startswith("What's new in v2.20")


def test_fetch_falls_back_to_swos2():
    routes = {
        "https://upgrade.mikrotik.com/swos2/css999/LATEST": "2.21.1800000000\n",
        "https://upgrade.mikrotik.com/swos2/css999/CHANGELOG": "What's new in v2.21:\n",
    }
    info = _fetch(routes, "CSS999-8G")
    assert info.latest_version == "2.21"
    assert info.changelog == "What's new in v2.21:"


def test_fetch_unknown_model_is_none():
    assert _fetch({}, "CSS610-8G-2S+") is None


def test_fetch_without_changelog_still_reports_version():
    routes = {"https://upgrade.mikrotik.com/swos/css326.LATEST": "2.20.1796297227\n"}
    info = _fetch(routes, "CSS326-24G-2S+")
    assert info.latest_version == "2.20" and info.changelog is None


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
