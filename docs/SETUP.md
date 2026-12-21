# Connect Spotify, Proxmox and guest SSH

Hyprland and Plasma share the local Spotify and Proxmox settings. Run the laptop commands as your normal user. Run the server commands only on the Proxmox VE host. Keep token secrets, callback URLs with codes and private keys out of Git and chat.

## 1. Spotify cassette

For play/pause and direct track links, open Spotify Desktop, sign in, play one song and run this in Kitty.

```bash
playerctl -l
playerctl --player=spotify metadata --format '{{artist}} — {{title}}'
```

Look for a player beginning with spotify. In the music tab click the cassette, paste a full open.spotify.com/track link and choose Play linked track. Web API setup enables catalog search and Spotify Connect.

### Enable search

1. Sign in to the [Spotify developer dashboard](https://developer.spotify.com/dashboard) with the Premium account that owns the app. Choose Create app.
2. Enter **KamikazeOS Cassette** as the name and **Personal desktop music search and local playback** as the description. Choose Web API if asked. Leave the website empty if optional.
3. Add exactly the redirect URI below. Save the app, open Settings and copy the Client ID. The helper uses PKCE and does not need your client secret.

```text
http://127.0.0.1:8765/callback
```

4. In Kitty run this. Paste the Client ID when prompted and approve in the browser on this laptop within 150 seconds.

```bash
python3 ~/.config/kamikazeos/bin/spotify.py connect
```

5. The saved grant covers both editions. Do not reconnect on each login. Check without a browser using `python3 ~/.config/kamikazeos/bin/spotify.py status`. If an older grant is missing device access, use `python3 ~/.config/kamikazeos/bin/spotify.py authorize-devices` once. Verify search.

```bash
python3 ~/.config/kamikazeos/bin/spotify.py search "Daft Punk One More Time"
```

Open Music → cassette, type the artist and song, press Enter, then choose a track. Laptop starts Spotify if needed and sends the song via playerctl. For another device, choose Connect, select a device and then click the track. This requires Spotify Premium and an available device. The sliders and transport stay local. If the callback is rejected, check the exact URI, including 127.0.0.1, the port and absence of a trailing slash. If the account cannot create an app, direct track links still work.

To remove the local session run `python3 ~/.config/kamikazeos/bin/spotify.py disconnect` and revoke the app in your Spotify account.

## 2. Proxmox VE

### On the server

Use the Proxmox web UI → your node → Shell as an administrator. The following creates a dedicated API-only user with node and storage monitoring. No administrator role, host power permission or guest console permission is required. Run once for a fresh account. If the user or role already exists, review it first. Do not remove or overwrite another integration.

```bash
pveum user add kami-bar@pve -comment "Personal desktop dashboard" &&
pveum role add KamiNodeView -privs "Sys.Audit" &&
pveum role add KamiDiskView -privs "Datastore.Audit" &&
pveum role add KamiGuestView -privs "VM.Audit" &&
pveum role add KamiGuestPower -privs "VM.Audit VM.PowerMgmt" &&
pveum user token add kami-bar@pve desktop -privsep 1
```

Save the **value** shown once in a password manager. The **full-tokenid** is `kami-bar@pve!desktop`. The secret is only the value. If you have an existing dedicated token, you can assign equivalent permissions in Datacenter → Permissions instead.

Grant monitoring on nodes and storage. Both the user and its separated token need the grants.

```bash
pveum acl modify /nodes -user kami-bar@pve -role KamiNodeView &&
pveum acl modify /nodes -token 'kami-bar@pve!desktop' -role KamiNodeView &&
pveum acl modify /storage -user kami-bar@pve -role KamiDiskView &&
pveum acl modify /storage -token 'kami-bar@pve!desktop' -role KamiDiskView
```

List guests on the current node. For a cluster check each relevant node before choosing IDs.

```bash
pct list
qm list
```

Run this interactive block once for each desired guest. Type its numeric ID. Choose **view** for monitoring and SSH or **power** to also grant power actions. The ID must exist locally on this node. VM.PowerMgmt permits disruptive actions even from other API clients with this token. Grant it only where needed. This block adds grants and is not a downgrade or revocation tool.

```bash
(
  read -rp "VM or CT ID: " id
  [[ "$id" =~ ^[1-9][0-9]{2,8}$ ]] || exit 1
  pct config "$id" 2>/dev/null | grep '^hostname:' || qm config "$id" 2>/dev/null | grep '^name:' || exit 1
  read -rp "Check the name above. Type view or power: " mode
  case "$mode" in
    view) role=KamiGuestView ;;
    power) role=KamiGuestPower ;;
    *) exit 1 ;;
  esac
  pveum acl modify "/vms/$id" -user kami-bar@pve -role "$role" &&
  pveum acl modify "/vms/$id" -token 'kami-bar@pve!desktop' -role "$role"
)
```

### On the laptop

Connect over your LAN or trusted VPN. The hostname must resolve to your server and match the certificate. With a private Proxmox CA, get the public `/etc/pve/pve-root-ca.pem` from the host via a verified SSH connection. For example, replace the example hostname and account with your own trusted SSH login that has read access.

```bash
mkdir -p ~/.config/kamikaze-pve
chmod 700 ~/.config/kamikaze-pve
scp admin@pve.example.net:/etc/pve/pve-root-ca.pem ~/.config/kamikaze-pve/pve-root-ca.pem
```

Skip the copy for a system-trusted certificate. Never copy a private CA key. Open Dashboard → Proxmox → Setup or run this.

```bash
python3 ~/.config/kamikazeos/bin/pve.py setup
```

| Field | Enter |
|---|---|
| HTTPS server | Your real origin, for example `https://pve.example.net:8006`, without /api2/json |
| Token ID | `kami-bar@pve!desktop` |
| Token secret | The one-time value only |
| CA | Select the trusted PEM above or leave blank for system trust |

Kitty tests the connection and saves it only after verification. Ctrl+C cancels. The shared owner-only file survives updates. The secret prompt hides input. Leave it blank to keep the existing token for unchanged URL, ID and CA. Verify the read path without sending a power action.

```bash
python3 ~/.config/kamikazeos/bin/pve.py
```

In **Manage power**, enter the complete list of approved guest IDs separated by spaces. Enter alone keeps the existing selection. Type the displayed action name to confirm a power request. Expand a guest to use its controls. Prefer Shut down or Restart. Force stop and VM hard reset can lose unsaved work. The bar refreshes every 30 seconds. Verify task completion in Proxmox. Local selection alone cannot grant permissions.

If you see HTTP 401, check the token ID, value and expiry. For missing guests or 403, check grants on both identities and the exact VM ID. For TLS errors, check the certificate hostname and CA. Never disable verification. Keep the API private.

## 3. SSH into a guest

The guest needs a reachable SSH server and an account. Expand a running guest → SSH and enter your actual `user@guest-hostname` or SSH alias. Press Enter to reuse it next time, or type `-` to forget it. Check the host key fingerprint against the guest console before accepting it. Use the guest address, not the Proxmox address. The API token is never an SSH password. See [SSH key setup](CONNECTIONS.md#ssh-in-kitty).

## References

[Spotify getting started](https://developer.spotify.com/documentation/web-api/tutorials/getting-started) · [Redirect URI rules](https://developer.spotify.com/documentation/web-api/concepts/redirect_uri) · [Proxmox user management](https://pve.proxmox.com/pve-docs/pveum.1.html)
