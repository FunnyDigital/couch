import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from fastapi import HTTPException

ITEM_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")


def configuration():
    base_url = os.environ.get("JELLYFIN_URL", "").strip().rstrip("/")
    api_key = os.environ.get("JELLYFIN_API_KEY", "").strip()
    return base_url, api_key


def configured():
    base_url, api_key = configuration()
    return bool(base_url and api_key)


def _request(url, api_key, headers=None):
    request_headers = {"X-Emby-Token": api_key, **(headers or {})}
    try:
        return urllib.request.urlopen(
            urllib.request.Request(url, headers=request_headers),
            timeout=20,
        )
    except urllib.error.HTTPError as exc:
        raise HTTPException(502, "Jellyfin rejected the request") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(502, "Could not reach the Jellyfin server") from exc


def list_items(search="", start=0, limit=100):
    base_url, api_key = configuration()
    if not base_url or not api_key:
        raise HTTPException(503, "Jellyfin is not configured on this server")
    params = {
        "Recursive": "true",
        "IncludeItemTypes": "Movie,Episode",
        "Fields": "Overview,RunTimeTicks",
        "SortBy": "SortName",
        "StartIndex": str(start),
        "Limit": str(limit),
    }
    if search:
        params["SearchTerm"] = search[:100]
    url = f"{base_url}/Items?{urllib.parse.urlencode(params)}"
    with _request(url, api_key, {"Accept": "application/json"}) as response:
        data = json.loads(response.read())
    return {
        "items": [_public_item(item) for item in data.get("Items", []) if item.get("Id")],
        "total": data.get("TotalRecordCount", 0),
    }


def get_item(item_id):
    base_url, api_key = configuration()
    if not base_url or not api_key:
        raise HTTPException(503, "Jellyfin is not configured on this server")
    if not ITEM_ID.fullmatch(item_id):
        raise HTTPException(400, "Invalid Jellyfin item ID")
    url = f"{base_url}/Items/{urllib.parse.quote(item_id)}?Fields=Overview,RunTimeTicks"
    with _request(url, api_key, {"Accept": "application/json"}) as response:
        item = json.loads(response.read())
    return _public_item(item)


def _public_item(item):
    return {
        "id": item["Id"],
        "name": item.get("Name", "Untitled"),
        "type": item.get("Type", ""),
        "year": item.get("ProductionYear"),
        "duration": item.get("RunTimeTicks"),
    }


def open_stream(item_id, range_header=None):
    base_url, api_key = configuration()
    if not base_url or not api_key:
        raise HTTPException(503, "Jellyfin is not configured on this server")
    if not ITEM_ID.fullmatch(item_id):
        raise HTTPException(400, "Invalid Jellyfin item ID")

    params = urllib.parse.urlencode({"static": "true"})
    headers = {}
    if range_header:
        headers["Range"] = range_header
    url = f"{base_url}/Videos/{urllib.parse.quote(item_id)}/stream?{params}"
    try:
        response = urllib.request.urlopen(
            urllib.request.Request(url, headers={"X-Emby-Token": api_key, **headers}),
            timeout=30,
        )
    except urllib.error.HTTPError as exc:
        if exc.code == 416:
            response = exc
        elif exc.code == 404:
            raise HTTPException(404, "Jellyfin video not found") from exc
        else:
            raise HTTPException(502, "Jellyfin could not stream this video") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(502, "Could not reach the Jellyfin server") from exc
    return response
