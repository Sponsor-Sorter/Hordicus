import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime

REPO = "Sponsor-Sorter/Hordicus"
API = "https://api.github.com/repos/" + REPO
GUILD = "1552823658060324974"
DOWNLOADS = "1552836731919798414"
GENERAL = "1552836762575835177"
LEDGER = "discord-release-receipts"
CUTOFF = "2026-12-04T07:14:20Z"

class Stop(Exception):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request(url, method="GET", body=None, github=False):
    headers = {"Content-Type": "application/json", "User-Agent": "Hordicus-Notifier"}
    if github:
        headers.update({"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
    try:
        req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers, method=method)
        with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as response:
            raw = response.read(2000001)
            if len(raw) > 2000000:
                raise Stop("Response too large")
            return json.loads(raw) if raw else {}
    except Stop:
        raise
    except urllib.error.HTTPError as error:
        raise Stop("HTTP " + str(error.code) + " during " + method + "; inspect ledger, no automatic retry") from None
    except Exception:
        raise Stop(method + " outcome uncertain; inspect ledger, no automatic retry") from None

def require(ok, message):
    if not ok:
        raise Stop(message)

def offline_archives(tag, assets):
    archives = [a for a in assets if "Offline-Installer" in (a.get("name") or "")]
    if not archives:
        return []
    expected = ["Hordicus-" + tag + "-Offline-Installer-" + str(i) + "-of-4.zip" for i in range(1, 5)]
    require(len(archives) == 4 and {a.get("name") for a in archives} == set(expected), "Complete matching 1-of-4 through 4-of-4 offline installer required")
    return [next(a for a in archives if a["name"] == name) for name in expected]

def validate_release(release, assets):
    tag = release.get("tag_name", "")
    match = re.fullmatch(r"v(3)\.(\d+)\.(\d+)", tag)
    require(match and tuple(map(int, match.groups())) > (3, 1, 4), "Old or non-v3 release")
    require(release.get("draft") is False and release.get("prerelease") is True, "Published playtest prerelease required")
    require(type(release.get("id")) is int and release["id"] > 0, "Invalid release ID")
    published = release.get("published_at", "")
    require(published >= CUTOFF and published.endswith("Z"), "Pre-deployment release rejected")
    require(release.get("html_url") == "https://github.com/" + REPO + "/releases/tag/" + tag, "Release URL mismatch")
    require(release.get("name", "").startswith("Hordicus " + tag + " - "), "Unexpected edition title")
    body = release.get("body", "")
    require("Windows Unreal playtest" in body and ("Hordicus-Setup.exe" in body or "Hordicus Setup.exe" in body) and "Hordicus.exe" in body, "Unexpected edition/install format")
    require(isinstance(assets, list) and 3 <= len(assets) < 100, "Incomplete or excessive assets")
    names = [a.get("name") for a in assets]
    require(len(names) == len(set(names)), "Duplicate asset names")
    archives = offline_archives(tag, assets)
    archive_names = {a["name"] for a in archives}
    expected = ["Hordicus-Setup.exe", "hordicus-update-v1.json", "hordicus-update-v1.sha256"]
    for name in expected:
        require(names.count(name) == 1, "Missing installer/update manifest")
    require(any(re.fullmatch(r"hordicus-blob-sha256-[0-9a-f]{64}\.bin", n or "") for n in names), "Content blobs missing")
    for asset in assets:
        name = asset.get("name", "")
        require(name in expected or name in archive_names or name in {"SHA256SUMS.txt", "READ-ME-FIRST.txt"} or re.fullmatch(r"hordicus-blob-sha256-[0-9a-f]{64}\.bin", name), "Unexpected asset format")
        require(asset.get("state") == "uploaded" and type(asset.get("id")) is int and type(asset.get("size")) is int and asset["size"] > 0, "Incomplete asset")
        require(re.fullmatch(r"sha256:[0-9a-f]{64}", asset.get("digest", "")), "Asset digest missing")
        require(asset.get("browser_download_url") == "https://github.com/" + REPO + "/releases/download/" + tag + "/" + name, "Asset URL mismatch")
        if name.startswith("hordicus-blob-sha256-"):
            require(asset["digest"] == "sha256:" + name[21:-4], "Blob name/digest mismatch")
    return tag

def downloads_message(release, assets, title):
    archives = offline_archives(release["tag_name"], assets)
    header = "**" + title + " | 3D Unreal Windows Playtest**\n" + release["html_url"]
    if archives:
        links = "\n".join(str(i) + ". " + a["browser_download_url"] for i, a in enumerate(archives, 1))
        return header + "\n\n**Complete offline installer: download ALL FOUR ZIPs**\n" + links + "\n\nExtract **ALL four ZIPs into the same folder**, then run **Hordicus Setup.exe** beside the **Payload** folder. Keep the complete extracted set together. The first installation uses the included game files; **no game download during local setup**.\n\n**Existing players:** launch **Hordicus.exe** in your installed folder for later updates. Close the game before installing, importing saves or updating. Follow the release page for free-space requirements, save/import instructions, changes and testing limits. This is a prerelease playtest; include the version and reproduction steps with bug reports."
    installer = next(a["browser_download_url"] for a in assets if a["name"] == "Hordicus-Setup.exe")
    return header + "\n\n**Installer:** " + installer + "\nDownload and run **Hordicus-Setup.exe**, then follow this release page’s exact installation, free-space, save/import and update instructions. Start **Hordicus.exe** in the installed folder and keep its folders together. Close the game before installing/importing/updating. Source archives and individual content blobs are not the game installer.\n\nThis is a prerelease playtest. See the release page for changes, co-op requirements and testing limits. Please include the version and reproduction steps with bug reports."

def run(event, env, get=request):
    require(env.get("GITHUB_REPOSITORY") == REPO and env.get("GITHUB_EVENT_NAME") == "release" and env.get("GITHUB_RUN_ATTEMPT") == "1", "Release first attempt only")
    require(event.get("action") == "published" and event.get("repository", {}).get("full_name") == REPO, "Unexpected event")
    original = event.get("release", {})
    rid = original.get("id")
    require(type(rid) is int and rid > 0, "Invalid event release")
    release = get(API + "/releases/" + str(rid), github=True)
    require(release.get("id") == rid and release.get("tag_name") == original.get("tag_name") and release.get("published_at") == original.get("published_at"), "Release event identity changed")
    assets = get(API + "/releases/" + str(rid) + "/assets?per_page=100", github=True)
    tag = validate_release(release, assets)
    hooks = {}
    for label, key, channel in [("downloads", "DISCORD_DOWNLOADS_WEBHOOK", DOWNLOADS), ("general", "DISCORD_RELEASE_WEBHOOK", GENERAL)]:
        url = env.get(key, "")
        require(re.fullmatch(r"https://discord\.com/api(?:/v10)?/webhooks/\d+/[A-Za-z0-9_-]+", url), "Official webhook required")
        meta = get(url)
        require(meta.get("guild_id") == GUILD and meta.get("channel_id") == channel and meta.get("type") == 1 and str(meta.get("id", "")).isdigit(), "Webhook destination mismatch")
        hooks[label] = (url, meta["id"])
    require(hooks["downloads"][1] != hooks["general"][1], "Distinct hooks required")
    title = re.sub(r"[@\r\n*\[\]<>]", "", release["name"])[:150]
    releaseurl = release["html_url"]
    downloads = downloads_message(release, assets, title)
    require(len(downloads) <= 2000, "Downloads too long")
    # Create-only Git ref is an atomic permanent ambiguity guard, never removed automatically.
    get(API + "/git/refs", "POST", {"ref": "refs/tags/hordicus-discord-release-" + str(rid), "sha": env["GITHUB_SHA"]}, True)
    receipt = {"release_id": rid, "tag": tag, "run_id": env["GITHUB_RUN_ID"], "state": "attempt_started"}
    receipt_sha = None
    def persist():
        nonlocal receipt_sha
        data = {"message": "Record " + tag + " Discord receipt", "branch": LEDGER, "content": base64.b64encode(json.dumps(receipt, indent=2).encode()).decode()}
        if receipt_sha:
            data["sha"] = receipt_sha
        saved = get(API + "/contents/receipts/" + str(rid) + ".json", "PUT", data, True)
        receipt_sha = saved["content"]["sha"]
    def post(label, channel, content, ping):
        url, hookid = hooks[label]
        result = get(url + "?wait=true", "POST", {"username": "Hordicus Announcer", "content": content, "allowed_mentions": {"parse": ["everyone"] if ping else []}})
        require(result.get("channel_id") == channel and result.get("webhook_id") == hookid and str(result.get("id", "")).isdigit(), "POST identity uncertain")
        mid = result["id"]
        receipt[label] = {"message_id": mid, "message_url": "https://discord.com/channels/" + GUILD + "/" + channel + "/" + mid, "verified": False}
        print(label + " POST receipt: " + json.dumps(receipt[label]), flush=True)
        persist()
        readback = get(url + "/messages/" + mid)
        require(readback.get("id") == mid and readback.get("channel_id") == channel and readback.get("webhook_id") == hookid and readback.get("content") == content and readback.get("mention_everyone") is ping and not readback.get("mentions") and not readback.get("mention_roles"), "Readback mismatch; no automatic retry")
        receipt[label].update({"verified": True, "mention_everyone": ping})
        persist()
        return receipt[label]["message_url"]
    persist()
    dlink = post("downloads", DOWNLOADS, downloads, False)
    general = "@everyone **" + title + " is live!**\nThe latest 3D Hordicus Unreal Windows playtest is available.\n\n**Download + installer instructions:** " + dlink + "\n**Exact release / changes / testing limits:** " + releaseurl
    require(len(general) <= 2000, "General too long")
    post("general", GENERAL, general, True)
    receipt["state"] = "complete"
    persist()
    print("COMPLETE " + json.dumps(receipt), flush=True)
    return receipt

if __name__ == "__main__":
    try:
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
            run(json.load(handle), os.environ)
    except Stop as error:
        print("STOP: " + str(error), flush=True)
        sys.exit(1)
    except Exception:
        print("STOP: configuration error; inspect durable receipts, no retry", flush=True)
        sys.exit(1)
