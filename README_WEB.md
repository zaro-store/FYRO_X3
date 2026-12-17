# FYRO_X3 SECRET LAB — Web Preview

This repository now includes the first browser-based FYRO_X3 interface in `index.html`.

## Run on your Windows PC using a LAN IP

1. Download/clone this repository to your PC.
2. Open PowerShell in the folder containing `index.html`.
3. Run:

   ```powershell
   py -m http.server 8080 --bind 0.0.0.0
   ```

4. Run `ipconfig` in another PowerShell window and find the active Wi-Fi/Ethernet **IPv4 Address** (usually a private address such as `192.168.x.x`).
5. On the same home network, open `http://YOUR-IPv4-ADDRESS:8080` in Chrome.

Stop the server with Ctrl+C. Only allow access on a trusted private network; do not port-forward this preview to the public internet.

## Important security status

- This is an interface preview, **not yet a private authenticated service**. It currently has no login enforcement or server-side access control.
- Do not put secrets, passwords, private case details, or personal data into this preview.
- Before treating it as private, the next stage must add server-side authentication, secure sessions, HTTPS, and appropriate access controls.
- The browser cannot directly read Windows Defender/Firewall status, run ADB, or scan the local network. Those features need a carefully limited local helper. The preview labels these capabilities honestly rather than pretending they are active.
- The URL review is heuristic only. The Malware Lab calculates a local SHA-256 hash; it does not execute or upload files.
- The terminal is a safe preview command interface and does not execute operating-system commands.

The old Windows desktop app remains unchanged.
