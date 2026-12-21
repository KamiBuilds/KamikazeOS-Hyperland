"""Spotify catalog search via PKCE and local desktop playback via MPRIS."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse as url
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"kamikaze-spotify"
CACHE = ROOT/"session.json"
REDIRECT = "http://127.0.0.1:8765/callback"
ACCOUNT = "https://accounts.spotify.com"
SETUP = "Connect Spotify once with the README setup command, or paste a Spotify track link."
TRACK = re.compile(r"(?:spotify:track:|https://open\.spotify\.com/(?:intl-[a-zA-Z-]+/)?track/)([a-zA-Z0-9]{22})/?(?:[?#].*)?")

class Notice(Exception):
    pass

def fetch(endpoint, form=None, token=None):
    data = url.urlencode(form).encode() if form else None
    headers = {"Authorization": "Bearer " + token} if token else {}
    request = urllib.request.Request(endpoint, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=9) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise Notice({400: "Check the app settings and reconnect Spotify.",
                      401: SETUP, 403: "Spotify denied access. Check app and account permissions.",
                      429: "Spotify rate limit. Try again later."}.get(error.code, "Spotify service unavailable.")) from None

def exchange(client, form, previous=None):
    response = fetch(ACCOUNT+"/api/token", dict(form, client_id=client))
    session = dict(client=client, access=response["access_token"],
                   refresh=response.get("refresh_token") or previous,
                   expires=time.time()+int(response["expires_in"])-60)
    if not session["refresh"]:
        raise Notice(SETUP)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as stream:
        json.dump(session, stream)
    os.replace(stream.name, CACHE)
    return session["access"]

def access():
    if not CACHE.is_file():
        raise Notice(SETUP)
    session = json.loads(CACHE.read_text())
    if session["expires"] > time.time():
        return session["access"]
    return exchange(session["client"], dict(grant_type="refresh_token",
                    refresh_token=session["refresh"]), session["refresh"])

def connect(client):
    if not re.fullmatch("[a-zA-Z0-9]{16,64}", client):
        raise Notice("Enter the Client ID from your Spotify dashboard.")
    state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    link = ACCOUNT+"/authorize?"+url.urlencode(dict(client_id=client, response_type="code",
            redirect_uri=REDIRECT, state=state, code_challenge_method="S256", code_challenge=challenge))
    result = {}
    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            path = url.urlsplit(self.path)
            params = url.parse_qs(path.query)
            if path.path != "/callback" or params.get("state") != [state]:
                self.send_error(400)
                return
            result["code"] = params.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type","text/plain")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(b"Return to your terminal to check the connection.")
    with HTTPServer(("127.0.0.1",8765), Callback) as server:
        server.timeout = 1
        subprocess.Popen(["xdg-open",link], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic()+150
        while not result and time.monotonic()<deadline:
            server.handle_request()
    if not result.get("code"):
        raise Notice("Login cancelled or timed out.")
    exchange(client,dict(grant_type="authorization_code",code=result["code"],
                        code_verifier=verifier,redirect_uri=REDIRECT))
    return {"message":"Spotify connected for both editions."}

def search(query):
    query = query.strip()
    if not query or len(query)>200:
        raise Notice("Enter a title, artist or Spotify track link.")
    direct = TRACK.fullmatch(query)
    if direct:
        return {"tracks":[dict(id=direct[1],name="Play linked track",artist="Spotify")]}
    if query.startswith(("spotify:", "http:", "https:")):
        raise Notice("Use a full open.spotify.com/track link.")
    endpoint = "https://api.spotify.com/v1/search?"+url.urlencode(dict(q=query,type="track",limit=5))
    data = fetch(endpoint, token=access())
    rows = []
    for item in data["tracks"]["items"]:
        if item and re.fullmatch("[A-Za-z0-9]{22}",item.get("id") or "") and item.get("is_playable") is not False:
            rows.append(dict(id=item["id"],name=item["name"],
                             artist=", ".join(a["name"] for a in item["artists"])))
    return {"tracks":rows,"message":"" if rows else "No tracks found. Try the artist and title."}

def play(track):
    if not re.fullmatch("[a-zA-Z0-9]{22}",track):
        raise Notice("Invalid track.")
    def run(*args):
        return subprocess.run(["playerctl",*args],capture_output=True,text=True,timeout=4)
    name = next((p for p in run("-l").stdout.splitlines()
                 if p.lower().split(".")[0]=="spotify"),None)
    if not name:
        raise Notice("Open the Spotify desktop app, then click the track again.")
    if run("--player",name,"open","spotify:track:"+track).returncode:
        raise Notice("Spotify declined this track. Check the desktop app.")
    return {"sent":True}

def main(args):
    if args==["disconnect"]:
        CACHE.unlink(missing_ok=True)
        return {"message":"Local Spotify credentials removed."}
    if args==["connect"]:
        return connect(input("Spotify Client ID: ").strip())
    if len(args)==2 and args[0] in ("search","play"):
        return (search if args[0]=="search" else play)(args[1])
    raise Notice("Use connect, disconnect, search QUERY or play ID.")

if __name__=="__main__":
    try:
        reply=main(sys.argv[1:])
    except Notice as error:
        reply={"message":str(error)}
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        reply={"message":"Check network access, playerctl and Spotify setup, then retry."}
    print(json.dumps(reply))
