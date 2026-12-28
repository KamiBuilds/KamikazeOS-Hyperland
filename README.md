# KamikazeOS / Hyprland

**Fedora 45 · Wayland · hyprland** &nbsp; / &nbsp; [Other edition](https://github.com/KamiBuilds/KamikazeOS-Plasma) &nbsp; / &nbsp; [Proxmox, SSH & VPN](docs/CONNECTIONS.md) &nbsp; / &nbsp; [Wallpaper sources](#wallpapers)

A five-workspace Hyprland session alongside KDE. Switch back to Plasma at the login screen whenever you want.

![KamikazeOS top bar and dropdown](docs/preview.jpg)

*Interface preview with simulated data. The installer leaves your current display manager in place.*

## Start here

Use a normal user account in Plasma Wayland. Review the installer and DNF transaction before accepting. Keep this checkout for rollback.

The installer checks Fedora 45 x86_64 and asks before enabling the third-party [Hyprland COPR](https://github.com/AshBuk/Hyprland-Fedora). It backs up the affected Hyprland configs and selects legacy syntax for 0.50–0.54 or Lua for 0.55 and later 0.x releases.

```bash
git clone --branch hyprland https://github.com/KamiBuilds/KamikazeOS-Hyperland.git
cd KamikazeOS-Hyperland
bash install.sh --check
bash install.sh --install
```

Log out, choose **Hyprland** in the session menu and sign in. Move the pointer to the top edge to reveal the bar. The arrow opens the dashboard and keeps the bar visible. Dragging a picture to the top edge still reveals the save target. Changing the wallpaper updates the shell palette and Hyprlock background. Run `bash login-wallpaper.sh match-lock` to use the current Hyprlock wallpaper for system login and sync future carousel selections. This makes the images visible to all users before sign-in. Repeat to refresh, or run `bash login-wallpaper.sh disable` to undo.

## Automatic startup

Hyprland starts `bin/start-shell` at login. The launcher runs Quickshell independently of your terminal and retries up to three times after an exit, including a manual stop. A minute of stable operation resets the retry count. Repeated failures pause recovery until the next login. Check `~/.local/state/kamikazeos/shell.log` for details. Keep this hook as the only launcher. Plasma has its own startup settings.

For an existing installation, save your work and stop any foreground Quickshell test with Ctrl+C. From the repository directory run the following, then log out and choose Hyprland again.

```bash
git pull --ff-only &&
install -m 755 bin/start-shell ~/.config/kamikazeos/bin/start-shell &&
cp -a config/shell/. ~/.config/kamikazeos/shell/
```

## Super shortcuts

**Super** is the Windows or Meta key. The installer binds these only in Hyprland.

| Keys | Action |
|---|---|
| Super + Return / I | Open Kitty / show system meters |
| Super + D / Space | Keyboard dashboard / Rofi launcher (Fuzzel fallback) |
| Super + W | Browse wallpapers |
| Super + 1–5 | Switch workspace |
| Super + Shift + 1–5 | Move the active window to a workspace |
| Super + arrows | Focus a nearby window |
| Super + T | Study on workspace 5 with Packet Tracer and Jeremy’s IT Lab in Firefox |
| Super + F / V / Q | Toggle fullscreen / float / close window |
| Super + E / B | Open Dolphin / Google in the default browser |
| Super + S | Search files |
| Super + Shift + S / Print | Edit a region / full screen |
| Super + G | Toggle reduced effects for gaming |
| Super + L / Shift + Super + E | Lock / exit the session |
| Media volume and brightness keys | Adjust output, mute or change brightness |

Use F11 for Firefox’s own fullscreen. Tap **left Super** by itself to open or close the dashboard. Typing stays in your app. Use **Super+D** to capture arrow keys for dashboard navigation and **Esc** to return to the app with the panel open. Click a search or PIN field to type into it. A custom Super_L binding takes precedence during updates.

**Print** shows the full desktop in a temporary Quickshell overlay. It leaves the workspace layout intact. Escape discards the preview. If the bar is unavailable, the standalone editor is the fallback. **Super+Shift+S** selects a region. The toolbar below your image offers Pen, Highlight, Arrow, Box, Redact, Crop, color, width, undo and redo. Save (Ctrl+S) writes a PNG to `~/Pictures/Screenshots`. Copy image (Ctrl+C) places PNG data on the clipboard. Save + copy (Ctrl+Enter) does both. Esc discards the capture. Requires grim, slurp, wl-clipboard, python3-pillow and python3-pyqt6. The editor uses the current palette and does not require Satty or Swappy.

### Optional Afterglow login

The left-side welcome screen includes a clock, session selector, power actions and an English on-screen keyboard. Preview with the bundled 2B image or export `LOGIN_WALLPAPER="$HOME/Wallpapers/rayquaza.jpg"` before both preview and enable to use your own JPEG. Enabling again updates the managed theme and keeps the existing wallpaper by default. Disable wallpaper sync first for a fixed image. The preview needs a Qt 6 SDDM greeter. Your display manager stays unchanged.

Run `bash login.sh check` first. On Qt 6 SDDM, run `bash login.sh preview` with dummy credentials. Only enable with `bash login.sh enable` after checking the session chooser. This affects both desktops. Remove separately with `bash login.sh remove`. On Plasma Login Manager, select a background in KDE settings instead.

## What gets installed

| Component | What it does |
|---|---|
| Quickshell | Five workspace buttons and one dropdown for media, sound, Wi-Fi, Bluetooth, system meters, homelab, Proxmox and settings |
| Kitty + Zsh | Separate 72% opacity profile with DepartureMono Nerd Font Mono. Run `kamifetch` for shiny pixel Arcanine, or `kamistats` for meters |
| Fastfetch, btop and duf | CPU, memory, uptime, root disk and mounted filesystem usage |
| Playerctl and PulseAudio utilities | Playback and volume controls for compatible players and audio devices |
| NetworkManager and OpenSSH integration | Saved VPN profiles, optional Cisco client and guest SSH sessions |

Kitty uses **Ctrl + Shift + ↓ / ↑** for transparency. **Ctrl + Shift + Backspace** restores the preset and **Ctrl + Shift + 0** makes it opaque.

<details>
<summary>Exact packages requested by install.sh</summary>

```text
hyprland hyprlock hyprshutdown quickshell kitty zsh python3 rofi fuzzel swaybg mako grim slurp wl-clipboard brightnessctl btop duf fastfetch playerctl pulseaudio-utils bluez python3-gobject-base python3-pillow python3-tkinter python3-pyqt6 fontconfig nm-connection-editor openssh-clients qt6-qtdeclarative
```

</details>

Use `bash install.sh --configs-only` if dependencies are already present. Install Firefox, Packet Tracer, Spotify and Cisco Secure Client separately for those integrations. GPU drivers stay unchanged. [Connect your lab](docs/CONNECTIONS.md) for verified HTTPS monitoring and optional per-guest power controls.

## Switching between Hyprland and KDE

Update both installations with `bash update-desktop.sh` in each checkout. Use the same Linux user. Enable the Plasma edition once with `~/.local/bin/kami enable` in Plasma Wayland. The next session picks up the last KamikazeOS carousel selection and palette, including imported images. Native wallpaper settings outside the carousel are independent. The shared selection lives in `~/.config/kamikaze-shared/wallpaper.json`. Plasma keeps its original wallpaper for `kami restore`.

**Login screen (optional, machine-wide).** After choosing an image, run `bash login-wallpaper.sh check`, then `bash login-wallpaper.sh enable` from either checkout as your regular user. This needs administrator approval once and publishes a JPEG of each selected picture for everyone who can see the machine, including before sign-in. Supports Plasma Login with the Image plugin and SDDM with the installed Kamikaze Afterglow theme. The helper updates the file on disk. A cached greeter may only refresh at the next boot. Run `bash login-wallpaper.sh disable` before uninstalling or changing the display manager. Never restart the display manager during a working session.

**Audio mixer.** Applications with live playback streams appear under Devices, including muted and paused streams still exposed by PipeWire. Multiple streams from one app can have separate sliders. Click the speaker beside any output slider to toggle that device. The highlighted speaker without waves means muted. Volume is preserved.

## Spotify cassette

Open **Dashboard → Media**. Click the cassette, paste a full Spotify track link or a `spotify:track:` URI, press Enter and click the result to play it locally. Escape closes search. Playback uses playerctl and targets Spotify only. The tape title follows the actual player. By default, choosing a track starts an installed Spotify desktop app on demand (native or Flatpak). Sign in once first.

For playback elsewhere with the laptop client closed, select **Connect**, pick a Premium Spotify device, then click a track. The output resets to Laptop when you close search. Transport and volume stay local.

### Background playback and saved playlists

Run `bash cassette.sh enable` once from this checkout as your normal Fedora user. This installs Fedora runtime dependencies and downloads the official [Spotifyd 0.4.2](https://github.com/Spotifyd/spotifyd/releases/tag/v0.4.2) Linux default build. It checks the SHA-256 digest from GitHub and runs a version check before installing the executable and starting the shared user service. No Rust build is needed. If you prefer compiling, use `bash cassette.sh source` on a fresh install. Build output goes to `~/.config/kamikaze-spotify/build.log`. Spotifyd is an unofficial player requiring Premium. Its PulseAudio backend works with Fedora's PipeWire Pulse service. LAN discovery is disabled.

1. Open the Spotifyd sign-in URL in your browser and approve playback. Use the same Spotify account for the cassette. Spotifyd keeps its own credentials under `~/.config/kamikaze-spotify/auth`.
2. Approve access to private and collaborative playlists in the browser if asked. Existing cassette users can reuse their saved client ID. For a first connection see the Web API setup below. Repeat just this step with `python3 bin/spotify.py authorize-playlists`.
3. Open **Media → Playlists**. Saved and followed playlists load automatically. Use Next and Back to browse or type part of a name to filter all pages. Use Down and Enter to play a match. Click the tape for individual songs. Toggle **Shuffle** after playback starts.
4. Laptop playback now uses the background player. If it is unavailable the cassette reports an error and leaves the desktop app closed. Choosing Connect explicitly targets the selected device. Its shuffle indicator reflects the last setting sent during this selection.

Run `bash cassette.sh doctor` for service, player, playlist count and permission checks without account details. If playlists are missing, run `bash cassette.sh library` to grant library access with the same account as Spotifyd. Run `bash cassette.sh status` to check the service or `bash cassette.sh login` to repeat Spotifyd authorization. Run `bash cassette.sh disable` to stop autostart and restore desktop playback for both editions. This retains the local build and authorizations. Disable it separately when removing the last desktop. Only one setup is needed per Linux user. Both checkouts need the updated dashboard files.

### Enable title and artist search

1. Create a personal Web API application in the [Spotify developer dashboard](https://developer.spotify.com/dashboard). Spotify account eligibility and app limits apply.
2. Register exactly `http://127.0.0.1:8765/callback` as a redirect URI and save it.
3. After installation run `python3 ~/.config/kamikazeos/bin/spotify.py connect`. Enter the **Client ID** only. Approve access in your browser within 150 seconds.
4. Type a song or artist in the cassette and press Enter. Choose one of up to five results. Search terms go to Spotify on submission.

Both desktops use the same local authorization. A normal update, login or session change requires no setup. Check with `python3 ~/.config/kamikazeos/bin/spotify.py status` without launching a browser. The helper refreshes access automatically. Only use `authorize-devices` for an older search-only grant if Connect reports missing permissions. Spotify [requires renewed authorization after six months](https://developer.spotify.com/blog/2026-06-18-refresh-token-expiration) or if access is revoked. Run `connect` in that case to reuse the saved Client ID.

**Proxmox → SSH** opens Kitty immediately, without a cluster request. Enter a running guest ID, then its username. OpenSSH asks for the password when needed. A saved name, alias, IP or `user@host[:port]` also works. Type /import to save addresses or /edit 101 to change one. Ctrl+C clears the prompt. After disconnecting, choose another guest or type /quit. [SSH troubleshooting](docs/CONNECTIONS.md#ssh-in-kitty).

Proxmox uses the same saved API token in both desktops. Open **Proxmox → Setup** in the dashboard. A floating Kitty prompt tests and saves the connection. Press Ctrl+C to cancel. Expand any guest and confirm Start, Restart or Shut down directly in the panel. Proxmox checks VM.PowerMgmt for each request. Force stop and VM hard reset can lose unsaved work. SSH setup is independent. Keep the secret blank on later edits to reuse it for the same URL, token ID and CA. Changes to those fields require entering the secret. SSH and guest power confirmations stay separate.

[PKCE](https://developer.spotify.com/documentation/web-api/tutorials/code-pkce-flow) uses no client secret. Tokens are stored in plaintext in an owner-only file at `~/.config/kamikaze-spotify/session.json`. Keep it private. Run `python3 ~/.config/kamikazeos/bin/spotify.py disconnect` to remove it and revoke the app in Spotify account settings. Uninstalling a desktop leaves the connection intact.

## Files and Packet Tracer

Files opens the themed search. Enter or double-click reveals the result in Dolphin. **Open file** uses your default application, except for Packet Tracer labs (.pkt, .pka, .pkz) which use the Cisco launcher. Your desktop MIME settings stay unchanged.

Study uses the same launcher and opens Firefox on desktop 5. Check detection with `~/.config/kamikazeos/bin/packettracer --check`. The resolver checks PATH, common /opt locations and local installs. To override it, put one absolute executable path without quotes in `~/.config/kamikazeos/packettracer.path`. Cisco Packet Tracer must already be installed.

[Connect Spotify and Proxmox step by step](docs/SETUP.md)

## NetBird in Wi-Fi & Network

Install the NetBird client on the laptop and enroll it once with `netbird up`. The routing peer on your home server has a separate identity. Use the same NetBird account or organization. The dashboard reuses the laptop daemon's profile, without collecting setup keys or changing sudo rules. Follow the browser prompt if the session expires.

Open **Wi-Fi & Network → NetBird** to connect or disconnect. The card refreshes every five seconds while visible. **Route installed** means the laptop has an IPv4 route for `192.168.2.0/24` on its NetBird interface. SSH still depends on NetBird access policies and the guest firewall. For a different subnet, change `HOMELAB` in `bin/vpn.py` before updating. If the route is missing, verify that the laptop is included in the network's distribution group and that the route is selected in NetBird. Cisco and NetworkManager profiles remain independent.

## Bluetooth devices

Open the Bluetooth tab, turn Bluetooth on and expand **Devices**. Discovery runs for 15 seconds. Choose **Pair** on a nearby device or **Connect** on a saved one. Compare codes on both devices before confirming. For a keyboard, type the displayed code on the keyboard itself and press Enter. Battery level appears when BlueZ reports it. Use **Disconnect** to keep a pairing, or **× → Forget** to remove it. Select the connected headphones under Audio outputs if needed.

Use Up and Down to move between controls and Enter to activate them. Closing the drawer stops its Bluetooth helper, including any pending pairing. The helper uses the first powered adapter. On an existing Fedora installation, install `python3-gobject-base` if `/usr/bin/python3 -c 'from gi.repository import Gio'` fails.

## Keyboard and Capture

Open the dashboard. Left and Right cycle through its tabs in visual order. Up and Down move the focus ring among available controls. Enter activates the focused control. On a slider, Left and Right adjust the value. Move off the slider to switch tabs. Escape closes the panel. The cassette search field keeps normal text editing.

The cloud tab draws a weather scene from the current conditions with a night palette, moving clouds, rain, fog, snow and a cold indicator. Animation pauses while hidden.

In Capture, choose Full screen, Region or Active window, set a delay of 0–30 seconds and choose New capture. Use Pen, Arrow, Box, Redact or Crop. Redact paints a solid rectangle. Save a flattened PNG with Ctrl+S or choose a new path with Ctrl+Shift+S. Ctrl+C copies the image, Ctrl+Enter does both and Ctrl+Shift+Z redoes the last edit.

## Desktop and homelab update

From the repository folder run `bash update-desktop.sh` after pulling changes on an existing installation. This backs up affected files, replaces the managed shell components, helpers and private Zsh profile, and removes the retired service from your local list. Log out and back in afterwards. The top bar keeps the time. The desktop clock and note overlays are gone.

Open the cloud icon for [Open-Meteo](https://open-meteo.com/) weather. The forecast defaults to Den Haag and refreshes on opening and every 15 minutes while visible. Run `python3 ~/.config/kamikazeos/bin/weather.py "Rotterdam"` to save the first matching city locally, then click Refresh. City search sends the name to Open-Meteo and forecasts send coordinates. No GPS lookup.

Drag an image from Firefox or a local folder onto the top bar to save it to your system Pictures folder (usually `~/Pictures`). The original bytes are preserved and duplicate names get a number. The confirmation disappears after two seconds. The wallpaper carousel stays separate. If a site only provides a post link, open the image in its own tab and drag it from there. Remote images require direct public HTTPS access. Limit 32 MiB and 40 megapixels.

Open **Homelab → Edit servers**. Select a row by number or use + to add one. Enter a full HTTP or HTTPS address, choose y to enable checks and type s to save. Use trusted LAN or VPN addresses without credentials. Checks run on opening Homelab, every 30 seconds while visible and on Refresh. Up means 2xx. Redirects and login challenges get their own labels. Down indicates 5xx or connection failure from this laptop. TLS and other client errors are shown separately. Requests use HEAD with GET fallback for 405 and 501, without following redirects. No private addresses ship in the repository.

For the shiny Arcanine sprite use [pokemon-colorscripts](https://gitlab.com/phoneybadger/pokemon-colorscripts) on PATH. If missing, run `bash arcanine.sh` after install. The updater does this automatically. It fetches the artwork from GitLab once, without executing upstream scripts. If unavailable, Fastfetch shows text until the sprite is installed.

## Wallpapers

Both editions scan **~/Wallpapers** and an existing readable **/Wallpapers**. Drop JPG, PNG or WebP files directly into the folder and reopen the carousel. Keep your originals there when upgrading. Each edition has its own selected wallpaper and palette. Midnight is the fallback.

All eleven wallpapers come with matching palettes. Click a thumbnail to open the bundled image. The first five titles link to the original source pages.

| Preview | Preset | Accent | Resolution |
|---|---|---|---|
| [<img src="config/wallpapers/kafka.jpg" width="164" alt="kafka">](config/wallpapers/kafka.jpg) | [Kafka · Neon Rain](https://4kwallpapers.com/anime/kafka-honkai-star-19495.html) | `#e6a3d8` | 2048 × 1152 |
| [<img src="config/wallpapers/makima.jpg" width="164" alt="makima">](config/wallpapers/makima.jpg) | [Makima · Porcelain](https://www.pixiewall.com/wallpaper/chainsaw-man-makima-gesture-finger-gun-pointing-7819) | `#a0243d` | 2048 × 1152 |
| [<img src="config/wallpapers/2b.jpg" width="164" alt="2b">](config/wallpapers/2b.jpg) | [2B · Lunar Eclipse](https://hdqwalls.com/wallpaper/3840x2160/2b-nier-automata-2026) | `#c7d2e7` | 3840 × 2160 |
| [<img src="config/wallpapers/melancholia.jpg" width="164" alt="melancholia">](config/wallpapers/melancholia.jpg) | [Melancholia · Rain](https://backiee.com/wallpaper/anime/269208) | `#a1bccd` | 1920 × 1080 |
| [<img src="config/wallpapers/yoru.jpg" width="164" alt="yoru">](config/wallpapers/yoru.jpg) | [Yoru · Crimson War](https://www.pixiewall.com/wallpaper/yoru-chainsaw-man-war-devil-4k-15597) | `#fc6676` | 2048 × 1152 |
| [<img src="config/wallpapers/castle.jpg" width="164" alt="castle">](config/wallpapers/castle.jpg) | Castle · Moss Valley | `#c2ce95` | 1920 × 1080 |
| [<img src="config/wallpapers/alley.jpg" width="164" alt="alley">](config/wallpapers/alley.jpg) | Alley · After the Rain | `#ffb1ab` | 2048 × 1152 |
| [<img src="config/wallpapers/byakko.jpg" width="164" alt="byakko">](config/wallpapers/byakko.jpg) | Byakko · White Tiger | `#ffca99` | 2048 × 1152 |
| [<img src="config/wallpapers/frieren.jpg" width="164" alt="Frieren">](config/wallpapers/frieren.jpg) | [Frieren · Midnight Bloom](https://www.pixiewall.com/wallpaper/sousou-no-frieren-stars-night-4k-34365) | `#88b4ff` | 2048 × 1152 |
| [<img src="config/wallpapers/cobalt.jpg" width="164" alt="Golden sunglasses on cobalt blue">](config/wallpapers/cobalt.jpg) | Cobalt · Golden Hour | `#ffca21` | 2048 × 1152 |
| [<img src="config/wallpapers/reze.jpg" width="164" alt="Reze">](config/wallpapers/reze.jpg) | [Reze · Poison Garden](https://4kwallpapers.com/anime/chainsaw-man-the-22996.html) | `#d2a6ff` | 2048 × 1152 |

See [source links](config/wallpapers/sources.json), [palettes](config/themes.json) and the [font license](config/kitty/fonts/LICENSE). Artwork belongs to its respective creators.

## Restore from Plasma

Run `bash install.sh --rollback` from this checkout in Plasma or a TTY. This restores the backed-up Hyprland configuration. The COPR remains enabled. Review installed packages and dependencies before disabling it or removing RPMs.

Both removal paths retain packages, personal images and shared connection settings. Revoke unused Proxmox tokens on the server.

## Development

Edit [the shell](config/shell/shell.qml), [the terminal](config/kitty/kitty.conf) or [the helpers](bin/). The following tests use simulated services and isolated installs. Check actual hardware, compositor effects and live VPN or Proxmox connections on your own system.

```bash
python3 -B -m unittest discover -s tests
bash tests/test_rail.sh
bash tests/test_rollback.sh
```

## Moving windows and launching apps

Existing installation? Run `sudo dnf install rofi`, then `bash update-desktop.sh` and `hyprctl reload`. Open a fresh Kitty with **Super + Enter**. It starts tiled. On the Lua config, holding **Super** and pressing the left mouse button on a focused regular terminal detaches it for dragging. Release to leave it floating. SSH prompts still open floating. **Super + left drag** moves floating windows, **Super + right drag** resizes, and **Super + V** switches between floating and tiled. **Super + Space** or the grid opens Rofi. The 36px top bar keeps the five workspaces, track, clock, status menu and image drop zone.

For mouse-only title bars, run `bash terminal-bar.sh` from Hyprland with hyprpm and build tools installed. This opt-in installs the official [hyprbars plugin](https://github.com/hyprwm/hyprland-plugins/tree/main/hyprbars). It runs native code in Hyprland and adds bars to other decorated windows too. Use the matching Hyprland build and headers. After compositor upgrades run `hyprpm update`. Disable with `bash terminal-bar.sh --disable`. Modifier drag works independently.

## Import guest SSH targets

**Proxmox → SSH → /import** looks up visible containers and VMs, including static addresses on stopped guests. Enter the container login, VM login and container port when prompted. Edit by ID, review every destination, then type **s**. Existing targets are preserved unless edited. Use [the container setup guide](docs/CONNECTIONS.md#container-setup) to add a separate key-only listener.
