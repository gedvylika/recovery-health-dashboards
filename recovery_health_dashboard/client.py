"""Read-only official Garmin Personal API transport and HRV adapter."""
import getpass, math, json, os, tempfile, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path
from datetime import date

BASE = "https://personal.connectapi.garmin.com"
TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
ACTIVITIES = "/activitylist-service/activities/search/activities"
MAX_BYTES = 64 * 1024 * 1024


class SyncError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward authorization to a redirect target.
        return None


class GarminClient:
    def __init__(self, key):
        self.opener = urllib.request.build_opener(NoRedirect())
        token = self.request(TOKEN_PATH, "ApiKey " + key, method="POST", accept="*/*")
        self.token = token.decode("utf-8").strip()
        if len(self.token.split(".")) != 3 or any(c.isspace() for c in self.token):
            raise SyncError("Unexpected token response; no data requested.")

    def request(self, path, auth, params=None, method="GET", accept="application/json"):
        url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
        for attempt in range(4):
            req = urllib.request.Request(url, method=method, headers={
                "Authorization": auth, "Accept": accept, "User-Agent": "recovery-health-dashboard/0.1"})
            try:
                with self.opener.open(req, timeout=45) as res:
                    b = res.read(MAX_BYTES + 1)
                    if len(b) > MAX_BYTES:
                        raise SyncError("API response exceeds size limit.")
                    return b
            except urllib.error.HTTPError as e:
                # Do not log HTTP bodies, URL query strings or credentials.
                status = e.code
                if status in (401,403):
                    raise SyncError(f"Garmin authorization failed (HTTP {status}); check key/expiry.") from None
                if status != 429 and status not in (500,502,503,504) or attempt == 3:
                    raise SyncError(f"Garmin request failed (HTTP {status}).") from None
                delay = e.headers.get("Retry-After", "")
                time.sleep(min(60, int(delay)) if delay.isdecimal() else 2**attempt)
            except (urllib.error.URLError, TimeoutError):
                if attempt == 3:
                    raise SyncError("Garmin connection failed; retry later.") from None
                time.sleep(2**attempt)

    def get(self, path, params=None):
        raw = self.request(path, "Bearer " + self.token, params)
        try:
            return json.loads(raw) if raw else None
        except (ValueError, UnicodeError):
            raise SyncError("Expected JSON from Garmin.") from None

    def activities(self, offset, start, end):
        return self.get(ACTIVITIES, {"start": offset, "limit": 100, "startDate": start, "endDate": end})

    def download(self, ident):
        if not isinstance(ident, int) or ident <= 0:
            raise SyncError("Invalid activity identifier.")
        return self.request(f"/download-service/files/activity/{ident}", "Bearer " + self.token,
                            accept="application/zip, application/x-zip-compressed, application/octet-stream")

    def hrv(self, start, end):
        return self.get(f"/hrv-service/hrv/daily/{start}/{end}")


def read_key(key_file, save_key=False, *, allow_env=True):
    key_file = Path(key_file)
    if save_key:
        key = getpass.getpass("Garmin Personal API key (hidden): ").strip()
        if not key:
            raise SyncError("Key cannot be empty.")
        key_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Replace atomically; default Windows user-profile ACL applies.
        fd, tmp = tempfile.mkstemp(dir=key_file.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(key + "\n")
            os.replace(tmp, key_file)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        print("Key saved outside this repository in your user profile.")
        return key
    key = os.environ.get("GARMIN_PERSONAL_API_KEY") if allow_env else None
    if key is None and key_file.is_file():
        if os.name == "posix" and key_file.stat().st_mode & 0o077:
            raise SyncError("Key file is accessible to others; restrict permissions to 0600.")
        key = key_file.read_text(encoding="utf-8")
    if key is None:
        key = getpass.getpass("Garmin Personal API key (hidden, not saved): ")
    if not key.strip():
        raise SyncError("Key cannot be empty.")
    return key.strip()


def list_rows(value, wrappers, label):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for name in wrappers:
            if isinstance(value.get(name), list):
                return value[name]
            if name in value and value[name] is None:
                return []
    if value is None:
        return []
    raise SyncError(f"Unrecognized {label} response structure; no data guessed.")


def activity_ids(client, start, end):
    seen = set()
    for offset in range(0, 100_000, 100):
        before = len(seen)
        result = list_rows(client.activities(offset, start, end), ("activities","activityList"), "activity")
        for row in result:
            if not isinstance(row, dict):
                raise SyncError("Invalid activity result.")
            ident = row.get("activityId")
            if isinstance(ident, str) and ident.isascii() and ident.isdecimal():
                ident = int(ident)
            if type(ident) is not int or ident <= 0:
                raise SyncError("Missing valid activity ID.")
            if ident in seen:
                continue
            seen.add(ident)
            yield ident
        if len(result) < 100:
            return
        if len(seen) == before:
            raise SyncError("Activity pagination repeated; aborting instead of looping.")
    raise SyncError("Activity pagination limit reached.")


def positive_number(x):
    return x if type(x) in (int,float) and math.isfinite(x) and x > 0 else None


def normalize_hrv(value):
    rows = list_rows(value, ("hrvSummaries","summaries"), "HRV")
    for raw in rows:
        if not isinstance(raw, dict):
            raise SyncError("Invalid HRV row.")
        row = raw.get("hrvSummary", raw)
        try:
            day = date.fromisoformat(row["calendarDate"]).isoformat()
        except (KeyError, TypeError, ValueError):
            raise SyncError("HRV observation has no valid calendar date.") from None
        baseline = row.get("baseline") or {}
        if not isinstance(baseline, dict):
            raise SyncError("HRV baseline has unknown format.")
        if not any(k in row for k in ("lastNightAvg","weeklyAvg","baseline")):
            raise SyncError("Unknown HRV metric format; not importing guessed values.")
        yield {"date": day, "overnight_ms": positive_number(row.get("lastNightAvg")),
               "avg7_ms": positive_number(row.get("weeklyAvg")),
               "baseline_low_ms": positive_number(baseline.get("balancedLow")),
               "baseline_high_ms": positive_number(baseline.get("balancedUpper"))}


