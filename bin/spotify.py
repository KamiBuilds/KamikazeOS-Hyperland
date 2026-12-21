"""Spotify catalog search via PKCE and playback via MPRIS or Spotify Connect."""
import base64
import hashlib
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shutil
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
SCOPES = "user-read-playback-state user-modify-playback-state playlist-read-private playlist-read-collaborative"
ACCOUNT = "https://accounts.spotify.com"
SETUP = "Connect Spotify once with the README setup command, or paste a Spotify track link."
TRACK = re.compile(r"(?:spotify:track:|https://open\.spotify\.com/(?:intl-[a-zA-Z-]+/)?track/)([a-zA-Z0-9]{22})/?(?:[?#].*)?")

class Notice(Exception):
    pass

class Denied(Notice):
    pass

class Expired(Notice):
    pass

def fetch(endpoint, form=None, token=None):
    data = url.urlencode(form).encode() if form else None
    headers = {"Authorization": "Bearer " + token} if token else {}
    request = urllib.request.Request(endpoint, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=9) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code==400 and form and form.get("grant_type")=="refresh_token":
            try:
                expired=json.loads(error.read(4096)).get("error")=="invalid_grant"
            except (ValueError,AttributeError):
                expired=False
            if expired:
                raise Expired("Spotify authorization expired or revoked. Run spotify.py connect.") from None
        raise Notice({400: "Check the app settings and reconnect Spotify.",
                      401: SETUP, 403: "Spotify denied access. Check app and account permissions.",
                      429: "Spotify rate limit. Try again later."}.get(error.code, "Spotify service unavailable.")) from None

def exchange(client, form, previous=None, scopes=""):
    response = fetch(ACCOUNT+"/api/token", dict(form, client_id=client))
    session = dict(client=client, scope=response.get("scope",scopes), access=response["access_token"],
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
    # Both desktops can refresh the same session. Re-read after acquiring the lock.
    with (ROOT/".refresh.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        session = json.loads(CACHE.read_text())
        if session["expires"] > time.time():
            return session["access"]
        return exchange(session["client"], dict(grant_type="refresh_token",
                        refresh_token=session["refresh"]), session["refresh"],session.get("scope",""))

def connect(client):
    if not re.fullmatch("[a-zA-Z0-9]{16,64}", client):
        raise Notice("Enter the Client ID from your Spotify dashboard.")
    state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    link = ACCOUNT+"/authorize?"+url.urlencode(dict(client_id=client, response_type="code",
            scope=SCOPES,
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
                        code_verifier=verifier,redirect_uri=REDIRECT),scopes=SCOPES)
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

def player_api(path, body=None):
    req = urllib.request.Request("https://api.spotify.com/v1/me/player/"+path,
            headers={"Authorization":"Bearer "+access(), "Content-Type":"application/json"},
            method="GET" if body is None else "PUT",
            data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req,timeout=9) as response:
            return json.load(response) if body is None else {}
    except urllib.error.HTTPError as error:
        if error.code==403:
            raise Denied("Check Premium. For missing access use spotify.py authorize-devices once.") from None
        raise Notice({401: SETUP,
                      404:"Device unavailable. Refresh Connect and choose again.",
                      429:"Spotify rate limit. Try again later."}.get(error.code,"Spotify Connect unavailable.")) from None

def devices():
    rows = [dict(id=d["id"],name=d.get("name") or "Spotify")
            for d in player_api("devices").get("devices",[])
            if d.get("id") and not d.get("is_restricted") and not d.get("is_private_session")]
    return {"devices":rows,"message":"" if rows else "No available devices. Wake your Spotify device and retry."}

def playlists(query):
    token=access()
    # Older saved grants may not include a scope field. Ask the API first.
    scope=json.loads(CACHE.read_text()).get("scope","") if CACHE.is_file() else ""
    limited=bool(scope and "playlist-read-private" not in scope.split())
    needle=query.strip().casefold()
    rows=[]
    for offset in range(0,100001,50):
        try:
            page=fetch("https://api.spotify.com/v1/me/playlists?limit=50&offset="+str(offset), token=token)
        except Notice as error:
            if "denied" in str(error):
                raise Notice("Library access denied. Run bash cassette.sh library and approve playlist access.") from None
            raise
        for item in page.get("items") or []:
            if not item or not re.fullmatch('[a-zA-Z0-9]{22}',item.get('id') or ''):continue
            name=item.get('name') or 'Untitled'
            if needle not in name.casefold():continue
            owner=(item.get('owner') or {}).get('display_name') or 'Spotify'
            rows.append(dict(id=item['id'],name=name,artist=owner,playlist=True))
        if not page.get('next') or not page.get('items'):break
    message="Run bash cassette.sh library to include private playlists." if limited else ""
    return {"tracks":rows,"message":message or ("" if rows else "No saved playlists found for this account.")}


LAPTOP="KamikazeOS · Laptop"


def laptop_connect(uri, playlist):
    # Request a fresh ID. Never default to the active phone or another computer.
    matches=[d for d in devices()["devices"] if d["name"]==LAPTOP]
    if len(matches)!=1:return False
    path="play?"+url.urlencode(dict(device_id=matches[0]["id"]))
    player_api(path, {"context_uri":uri} if playlist else {"uris":[uri]})
    return True


def playing(name,uri,playlist):
    for _ in range(10):
        state=subprocess.run(["playerctl","--player",name,"status"],capture_output=True,text=True,timeout=3)
        if state.stdout.strip()=="Playing":
            if playlist:return True
            track=subprocess.run(["playerctl","--player",name,"metadata","xesam:url"],capture_output=True,text=True,timeout=3)
            if not track.stdout.strip() or uri.split(":")[-1] in track.stdout:return True
        time.sleep(.35)
    return False


def diagnose():
    # Deliberately omit credentials, account names, library contents and device IDs.
    report={"background":(ROOT/"background").exists()}
    for key,cmd in [("service",["systemctl","--user","is-active","kami-spotifyd.service"]),
                    ("mpris",["playerctl","-l"])]:
        try:
            value=subprocess.run(cmd,capture_output=True,text=True,timeout=4).stdout.strip()
            report[key]=value=="active" if key=="service" else any(x.startswith("spotifyd.") for x in value.splitlines())
        except (OSError,subprocess.SubprocessError):report[key]=False
    try:
        report["laptop_devices"]=sum(d["name"]==LAPTOP for d in devices()["devices"])
    except (Notice,OSError,ValueError) as e:report["laptop_devices"]=str(e) if isinstance(e,Notice) else "Unavailable"
    try:
        page=fetch("https://api.spotify.com/v1/me/playlists?limit=1",token=access())
        report["playlist_count"]=page.get("total")
        report["private_access"]="playlist-read-private" in json.loads(CACHE.read_text()).get("scope","").split()
    except (Notice,OSError,ValueError) as e:report["library"]=str(e) if isinstance(e,Notice) else "Unavailable"
    return report


def background_player():
    """Activate our systemd instance only when a local play request arrives."""
    unit='kami-spotifyd.service'
    def run(*cmd):
        return subprocess.run(cmd,capture_output=True,text=True,timeout=6)
    if run('systemctl','--user','start',unit).returncode:
        raise Notice("Spotifyd failed to start. Run bash cassette.sh status.")
    deadline=time.monotonic()+15
    activated=False
    while time.monotonic()<deadline:
        pid=run('systemctl','--user','show','-p','MainPID','--value',unit).stdout.strip()
        if pid.isdigit() and int(pid)>0:
            name='spotifyd.instance'+pid
            if name in run('playerctl','-l').stdout.splitlines():return name
            if not activated:
                activated=run('busctl','--user','call','rs.'+name,'/rs/spotifyd/Controls',
                              'rs.spotifyd.Controls','TransferPlayback').returncode==0
        time.sleep(.5)
    raise Notice("Spotifyd is not ready. Check bash cassette.sh status or sign in again.")


def shuffle(state,device=None):
    if state not in ('on','off'):raise Notice("Choose shuffle on or off.")
    if device:
        player_api("shuffle?"+url.urlencode(dict(device_id=device,state='true' if state=='on' else 'false')), {})
    else:
        players=subprocess.run(['playerctl','-l'],capture_output=True,text=True,timeout=4).stdout.splitlines()
        kind='spotifyd' if (ROOT/'background').exists() else 'spotify'
        name=next((x for x in players if x.split('.')[0].lower()==kind),None)
        if not name:raise Notice("Start a playlist on this laptop first.")
        if subprocess.run(['playerctl','--player',name,'shuffle',state],capture_output=True,timeout=5).returncode:
            raise Notice("Shuffle unavailable on this player.")
    return {"message":"Shuffle "+state,"shuffle":state=='on'}


def launch():
    if shutil.which("spotify"):
        cmd=["spotify"]
    elif shutil.which("flatpak") and not subprocess.run(
            ["flatpak","info","com.spotify.Client"],capture_output=True,timeout=4).returncode:
        cmd=["flatpak","run","com.spotify.Client"]
    else:
        raise Notice("No local Spotify installation. Choose Connect to play on another device.")
    subprocess.Popen(cmd,start_new_session=True,stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def play(track,device=None,playlist=False):
    if not re.fullmatch("[a-zA-Z0-9]{22}",track):
        raise Notice("Invalid track.")
    uri=("spotify:playlist:" if playlist else "spotify:track:")+track
    if device is not None:
        if not device.strip() or len(device)>256:
            raise Notice("Choose a Spotify device.")
        player_api("play?"+url.urlencode(dict(device_id=device)),{"context_uri":uri} if playlist else {"uris":[uri]})
        return {"remote":True}
    def run(*args):
        return subprocess.run(["playerctl",*args],capture_output=True,text=True,timeout=4)
    def player():
        return next((p for p in run("-l").stdout.splitlines()
                     if p.lower().split(".")[0]=="spotify"),None)
    background=(ROOT/'background').exists()
    if background:
        # Prefer targeted Spotify Connect. MPRIS can report success on OpenUri
        # while Spotifyd is still resolving the wrong album track.
        sent=False
        if CACHE.is_file():
            try:sent=laptop_connect(uri,playlist)
            except (Notice,OSError,ValueError):pass
        name=background_player()
        if sent and playing(name,uri,playlist):return {"sent":True}
        try:
            opened=subprocess.run(["busctl","--user","call","org.mpris.MediaPlayer2."+name,
                    "/org/mpris/MediaPlayer2","org.mpris.MediaPlayer2.Player","OpenUri","s",uri],
                    capture_output=True,text=True,timeout=12)
        except (OSError,subprocess.SubprocessError):
            raise Notice("Spotifyd did not respond. Run bash cassette.sh doctor.") from None
        if not opened.returncode and playing(name,uri,playlist):return {"sent":True}
        raise Notice("Playback did not start. Check the same Premium account is signed in. Run bash cassette.sh doctor.")
    name=player()
    if not name:
        launch()
        deadline=time.monotonic()+15
        while not name and time.monotonic()<deadline:
            time.sleep(.4)
            name=player()
        if not name:
            raise Notice("Spotify did not become ready. Check sign-in and retry.")
    if run("--player",name,"open",uri).returncode:
        raise Notice("Spotify declined playback. Check your selected player.")
    return {"sent":True}

def main(args):
    if args==["doctor"]:return diagnose()
    if args==["library"]:
        if CACHE.is_file():return connect(json.loads(CACHE.read_text())["client"])
        return connect(input("Spotify Client ID: ").strip())
    if args==["disconnect"]:
        CACHE.unlink(missing_ok=True)
        return {"message":"Local Spotify credentials removed."}
    if args in (["connect"],["authorize-devices"],["authorize-playlists"],["status"]):
        if CACHE.is_file():
            saved=json.loads(CACHE.read_text())
            try:
                access()
            except Expired:
                if args==["status"]: raise
                return connect(saved["client"])
            if args==["authorize-playlists"] and not set(SCOPES.split()).issubset(saved.get("scope","").split()):
                return connect(saved["client"])
            if args==["authorize-devices"] and not set(SCOPES.split()).issubset(saved.get("scope","").split()):
                # Older versions did not record scopes. Check first to avoid unnecessary consent.
                try:
                    devices()
                except Denied:
                    return connect(saved["client"])
            return {"message":"Spotify session saved for both desktops."}
        if args==["status"]: raise Notice(SETUP)
        return connect(input("Spotify Client ID: ").strip())
    if args in (["devices"],["devices",""]):
        return devices()
    if len(args)==2 and args[0]=="playlists":return playlists(args[1])
    if len(args) in (2,3) and args[0]=="playlist":return play(*args[1:],playlist=True)
    if len(args) in (2,3) and args[0]=="shuffle":return shuffle(*args[1:])
    if len(args)==3 and args[0]=="play":
        return play(args[1],args[2])
    if len(args)==2 and args[0] in ("search","play"):
        return (search if args[0]=="search" else play)(args[1])
    raise Notice("Use connect, disconnect, search QUERY, devices or play ID [DEVICE].")

if __name__=="__main__":
    try:
        reply=main(sys.argv[1:])
    except Notice as error:
        reply={"message":str(error)}
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        reply={"message":"Check network access, playerctl and Spotify setup, then retry."}
    print(json.dumps(reply))
