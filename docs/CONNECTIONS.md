# Connecting the dashboard

Both sessions use the same local Proxmox and Cisco settings. Configure services in the installed copy of `~/.config/kamikazeos/services.json`. Set a trusted URL and enable only the checks you want. Never commit your local settings.

## Proxmox bar
Open Dropdown → Proxmox → Setup. Enter your HTTPS origin including the port, the token ID and the secret locally. For example, https://pve.example.net:8006 and kami@pve!desktop. Use the certificate's hostname. For a private CA, choose the trusted PEM CA certificate obtained from your administrator. Test and save only succeeds when nodes are visible. Never send the token in chat.

In Proxmox VE use Datacenter → Permissions → Users to create a dedicated account. Under API Tokens create a privilege-separated token. Assign PVEAuditor to BOTH account and token for the resources you want to monitor. A propagated assignment on / gives cluster-wide read access. Prefer narrower scopes where possible. No write permission is needed. See https://pve.proxmox.com/pve-docs/pveum.1.html

The Proxmox tab shows online/visible nodes and the number of running guests. Click for CPU, RAM, uptime, per-node storage usage and visible VM/LXC states. Refresh runs every 30 seconds or on demand. A question mark indicates a failed check. Verify the server separately. Monitoring uses GET /api2/json/cluster/resources over verified HTTPS. Optional power actions are described below. The separate Homelab tab still checks HTTP reachability.

The secret is saved in plaintext in an owner-only file ~/.config/kamikaze-pve/access.json outside the rice. Rollback retains this file. To disconnect, delete it through Dolphin (Ctrl+H to show hidden files) and revoke the token in Proxmox. Keep it out of shared backups.

## Optional power controls
In Dropdown → Proxmox → Manage guests, select only the VM and container IDs that should have power controls. Saving a new connection clears this selection. Expand a selected guest to see available actions. Stopped guests offer Start. Running guests offer Restart, Shut down and Force stop. QEMU VMs also offer Hard reset. Use Restart for LXC. Force stop can lose data. Confirm the target. Reboot interrupts services. Hard reset can lose unsaved writes. An accepted task still needs to finish. Check Proxmox Tasks if uncertain.

Monitoring alone needs only audit privileges. For actions, create a custom Proxmox role containing VM.PowerMgmt and grant it to the dedicated user and privilege-separated token on each chosen /vms/ID path only. Avoid granting it at /. This permission allows other power actions outside this UI too. The server ACL is the security boundary. The local selection adds a check on guest type, ID and name. The client rechecks guest identity and state before sending a POST request. No real guest was changed during development.

## SSH in Kitty

Under Proxmox → Manage guests, select your guests and save. Expand a running guest and click SSH. Enter a trusted SSH alias or user@hostname and choose Open SSH in Kitty. The target is remembered for that guest. To change it, edit the field next time. Save an empty value to clear it. A stopped guest allows target setup only. Saving a new Proxmox connection clears selections and SSH targets.

The guest needs a reachable SSH server over LAN or VPN and an account you can log into. Use your own login and verify the host fingerprint on first connection. SSH uses OpenSSH credentials independently of the Proxmox token. An optional example in ~/.ssh/config follows. Replace the sample address and account before use. Then enter gitea-lab in the panel.

    Host gitea-lab
        HostName 192.0.2.101
        User kami
        Port 22

Only the destination is stored in ~/.config/kamikaze-pve/ssh.json. No SSH password is saved. The guest selection is shared with power controls. For SSH alone, keep the Proxmox account read-only. Actions still require server permission. Never forward port 8006 or SSH just to use the panel.

## Network panel

Dashboard → Wi-Fi & network. Cisco and NetworkManager are independent. Changing a VPN can interrupt an SSH session, so connect before opening remote terminals. These controls do not change VPN routing policies, DNS or split tunnelling.

- Cisco Secure Client 5 or AnyConnect must already be installed. The panel checks the standard /opt/cisco/secureclient/bin and /opt/cisco/anyconnect/bin directories. Click the gear → Gateway to save the trusted server address provided by your organisation. Only the address goes in ~/.config/kamikaze-vpn/gateway. Clear it by saving an empty field. Never enter a password in Gateway.
- Connect and Disconnect use Cisco's command line in Kitty. Authenticate at the Cisco prompt. Kitty closes when the command finishes. For browser SSO, a managed profile or if the CLI is unavailable, choose the gear → Cisco app ↗ and use the installed graphical client. If the client cannot report status, verify it in Cisco before acting. Reopen the panel for updated status. The panel checks every five seconds when visible.
- Expand Other VPNs to see saved NetworkManager VPN and WireGuard profiles. + Add profile opens nm-connection-editor when installed. Import the configuration from your provider using the appropriate NetworkManager plugin. The switch runs nmcli --ask in Kitty. No new VPN subscription, account or profile is bundled.
- Rollback keeps your wallpaper folders, saved gateway and NetworkManager profiles. Keep a separate copy of the rice's imported pictures and palettes before upgrading.

Tested with simulated VPN commands and Qt offscreen rendering. No live Cisco session, VPN credentials or real network changes were used.

The amber indicator shows a pending request. A green lock means the Cisco client reported Connected at the last status check. It does not verify Internet access, DNS or the routes protected by the VPN. The traffic numbers refer to the default interface. If the panel reports Unknown, check the Cisco app before reconnecting. The preview uses simulated responses and skips the external terminal and authentication windows.

