# Connecting the dashboard

Both sessions use the same local Proxmox and Cisco settings. Configure services in the installed copy of `~/.config/kamikazeos/services.json`. Set a trusted URL and enable only the checks you want. Never commit your local settings.

## Proxmox bar
Open Dropdown → Proxmox → Setup. Enter your HTTPS origin including the port, the token ID and the secret locally. For example, https://pve.example.net:8006 and kami@pve!desktop. Use the certificate's hostname. For a private CA, enter the path to the trusted PEM CA certificate obtained from your administrator. Setup automatically saves after a successful test with visible nodes. Never send the token in chat.

In Proxmox VE use Datacenter → Permissions → Users to create a dedicated account. Under API Tokens create a privilege-separated token. Assign PVEAuditor to BOTH account and token for the resources you want to monitor. A propagated assignment on / gives cluster-wide read access. Prefer narrower scopes where possible. Monitoring alone needs no write permission. For power control, add the following guest-specific role before testing. See https://pve.proxmox.com/pve-docs/pveum.1.html

The Proxmox tab shows online/visible nodes and the number of running guests. Click for CPU, RAM, uptime, per-node storage usage and visible VM/LXC states. Refresh runs every 30 seconds or on demand. A question mark indicates a failed check. Verify the server separately. Monitoring uses GET /api2/json/cluster/resources over verified HTTPS. Optional power actions are described below. The separate Homelab tab still checks HTTP reachability.

The secret is saved in plaintext in an owner-only file ~/.config/kamikaze-pve/access.json outside the rice. Rollback retains this file. To disconnect, delete it through Dolphin (Ctrl+H to show hidden files) and revoke the token in Proxmox. Keep it out of shared backups.

## Optional power controls

1. Open Datacenter → Permissions → Roles → Create. Name the role `KamiPower` and select only `VM.PowerMgmt`.
2. Under Permissions → Add → User Permission choose the path for one approved guest, for example `/vms/101`. Assign `KamiPower` to the dedicated user. Retain the audit grants.
3. Add an API Token Permission for the same path and role to the privilege-separated token. Repeat for each intended VM or LXC. Verify effective permissions for both identities.
4. Save the connection locally using Setup, then choose Manage power. Local buttons show your selection. Proxmox verifies permissions on every request.

In Dropdown → Proxmox → Manage power, select only the VM and container IDs that should have power controls. Changing server URL or token ID clears the selection. Rotating only the secret keeps it. Expand a selected guest to see available actions. Stopped guests offer Start. Running guests offer Restart, Shut down and Force stop. QEMU VMs also offer Hard reset. Use Restart for LXC. Force stop can lose data. Confirm Start, Restart or Shut down directly in the dropdown. More opens the force actions with a separate typed confirmation. Reboot interrupts services. Hard reset can lose unsaved writes. An accepted task still needs to finish. Check Proxmox Tasks if uncertain.

Monitoring alone needs only audit privileges. For actions, create a custom Proxmox role containing VM.PowerMgmt and grant it to the dedicated user and privilege-separated token on each chosen /vms/ID path only. Avoid granting it at /. This permission allows other power actions outside this UI too. The server ACL is the security boundary. The local selection adds a check on guest type, ID and name. The client rechecks guest identity and state before sending a POST request. No real guest was changed during development.

## SSH in Kitty

**SSH** at the top opens one wallpaper-themed Kitty prompt. Type a saved VMID or name, an OpenSSH alias or `user@host[:port]`. Entering an unknown ID requests a Proxmox lookup and lets you review the address before connecting. Use `/import` for batch setup or `/edit 101` to change a saved destination. Changing server URL or token ID clears the saved targets.

Ctrl+C clears local input. Once logged in, the remote terminal handles Ctrl+C as usual. After logout or a failed connection, select another guest. Use `/quit` or Ctrl+D at the local prompt to close. The launcher reads the current wallpaper palette on startup.

To diagnose a missing terminal, run `~/.config/kamikazeos/bin/control ssh` from Kitty. The launcher checks for a terminal, retries with Kitty defaults on early exit, and records startup status in `~/.local/state/kamikazeos/ssh-launch.log`. To use the prompt directly in the current terminal, run `python3 ~/.config/kamikazeos/bin/power.py ssh`.

The guest needs a reachable SSH server over LAN or VPN and an account you can log into. Use your own login and verify the host fingerprint on first connection. SSH uses OpenSSH credentials independently of the Proxmox token. An optional example in ~/.ssh/config follows. Replace the sample address and account before use. Then enter gitea-lab in the panel.

    Host gitea-lab
        HostName 192.0.2.101
        User kami
        Port 22
        IdentityFile ~/.ssh/id_ed25519_homelab
        IdentitiesOnly yes

If you need a dedicated key, use the commands below on the laptop, replacing the example login. Keep the private key local. Set a passphrase and verify the host fingerprint against the guest console.

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
test -e ~/.ssh/id_ed25519_homelab || ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_homelab
ssh-copy-id -i ~/.ssh/id_ed25519_homelab.pub kami@192.0.2.101
ssh gitea-lab
```

If password login is disabled, install the public key through the guest console instead. The SSH service must be active in the guest. The example uses its own network address, independent of the Proxmox host.

Only the destination is stored in ~/.config/kamikaze-pve/ssh.json. No SSH password is saved. SSH is independent of the Manage power selection. For SSH alone, keep the Proxmox account read-only. Actions still require server permission. Never forward port 8006 or SSH just to use the panel.

## Network panel

Dashboard → Wi-Fi & network. Cisco and NetworkManager are independent. Changing a VPN can interrupt an SSH session, so connect before opening remote terminals. These controls do not change VPN routing policies, DNS or split tunnelling.

- Cisco Secure Client 5 or AnyConnect must already be installed. The panel checks the standard /opt/cisco/secureclient/bin and /opt/cisco/anyconnect/bin directories. Click the gear → Gateway to save the trusted server address provided by your organisation. Only the address goes in ~/.config/kamikaze-vpn/gateway. Type `-` to forget the address. Never enter a password in Gateway.
- Connect and Disconnect use Cisco's command line in Kitty. Authenticate at the Cisco prompt. Kitty closes when the command finishes. For browser SSO, a managed profile or if the CLI is unavailable, choose the gear → Cisco app ↗ and use the installed graphical client. If the client cannot report status, verify it in Cisco before acting. Reopen the panel for updated status. The panel checks every five seconds when visible.
- Expand Other VPNs to see saved NetworkManager VPN and WireGuard profiles. + Add profile opens nm-connection-editor when installed. Import the configuration from your provider using the appropriate NetworkManager plugin. The switch runs nmcli --ask in Kitty. No new VPN subscription, account or profile is bundled.
- Rollback keeps your wallpaper folders, saved gateway and NetworkManager profiles. Keep a separate copy of the rice's imported pictures and palettes before upgrading.

Tested with simulated VPN commands and Qt offscreen rendering. No live Cisco session, VPN credentials or real network changes were used.

The amber indicator shows a pending request. A green lock means the Cisco client reported Connected at the last status check. It does not verify Internet access, DNS or the routes protected by the VPN. The traffic numbers refer to the default interface. If the panel reports Unknown, check the Cisco app before reconnecting. The preview uses simulated responses and skips the external terminal and authentication windows.


## Container setup

From the laptop checkout, run `bash tools/setup-lxc.sh 200 201` with your own container IDs. Enter the Proxmox node address and verify its SSH host key against the console. Requires administrative SSH as root on that node. If unavailable, copy tools/lxc-node.sh and the **public** key to the node by a trusted method and run `bash lxc-node.sh "$(awk '{print $2}' kami_lxc.pub)" 200 201` as root. Never copy a private key.

The laptop helper creates or reuses ~/.ssh/kami_lxc and sends only the public key. Choose a passphrase and use `ssh-add ~/.ssh/kami_lxc` with a running agent for reuse. The node records one random port in ~/.kami-lxc-port. Running Debian/Ubuntu containers need Bash, systemd, iproute2 and openssh-server with host keys. Stopped containers are skipped. Rerun after starting them. Other guests, existing accounts and port conflicts need manual review. No VMs are provisioned.

The separate kami-lxc-ssh.service listens on all guest IPv4 interfaces. Restrict its TCP port to trusted LAN or VPN clients in your firewall. No router or firewall changes are made. The random port alone provides little protection. The listener only allows the supplied key for the unprivileged kamiops user, with forwarding disabled. Existing SSH listeners keep their policies. Verify the printed host fingerprints on first use. To stop the extra listener inside a guest, run `systemctl disable --now kami-lxc-ssh.service`. This leaves the account and its files intact.

In **SSH → /import**, use kamiops and the printed port for containers. For VMs provide their existing username and edit individual targets as needed. The guest agent and audit permissions may be needed for live VM addresses. Fill missing entries with a verified alias or user@host:port. Saved records are local to ~/.config/kamikaze-pve/ssh.json. Quick SSH accepts their IDs and names. For a direct check use `ssh -i ~/.ssh/kami_lxc -p PORT kamiops@IP`.
