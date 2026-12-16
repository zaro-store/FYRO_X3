FYRO_X3 SECRET LAB v3.0.0

Windows desktop defensive security workstation with a neon-green command-center interface.

BUILD
- Install Python 3.10+ on Windows.
- Run BUILD_EXE.bat.
- Output: dist\FYRO_X3.exe (includes a generated FYRO shield application icon).

MODULES
Dashboard with animated local radar and event terminal; Network Intelligence for responding devices on the current private IPv4 /24; Cyber Defense read-only Windows Defender and Firewall checks; Android Recovery connection status and safe guidance; Website Security read-only HTTPS/header review; Scam Investigation local URL-format triage; Security Monitoring local event history; Case Management with persistent SQLite notes; Device Reset & Recovery safety guidance; Malware Lab static file metadata, SHA-256 and printable-string triage.

DATA
Case database and settings are stored under %LOCALAPPDATA%\FYRO_X3_SECRET_LAB.

LIMITATIONS & SAFETY
This is a defensive utility, not an operating system or a full antivirus/EDR. Network discovery can miss devices that block ping. Website checks are basic read-only checks and do not prove a site is safe. URL triage is not a reputation verdict. Static file strings and hashes do not prove malware status. Malware Lab never executes, modifies, spreads, hides, or generates malware. Android tools do not bypass screen locks, accounts, or Factory Reset Protection. Reset guidance warns about data loss.

UPDATES
The app checks the official FYRO_X3 GitHub release manifest and verifies SHA-256 before installing a published update. Automatic replacement is available only in a packaged Windows EXE and has not been validated on every Windows configuration.
