import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import socket, subprocess, threading, ipaddress, re, sqlite3, os, json, urllib.request, hashlib, sys, time, math
from pathlib import Path

APP = "FYRO_X3 SECRET LAB"
VERSION = "2.0.0"
BASE = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "FYRO_X3_SECRET_LAB"
BASE.mkdir(parents=True, exist_ok=True)
DB = BASE / "fyro_cases.db"
SETTINGS = BASE / "settings.json"
MANIFEST = "https://raw.githubusercontent.com/zaro-store/FYRO_X3/main/update-manifest.json"
DEFAULT = {"update_manifest_url": MANIFEST, "scan_timeout_ms": 500, "max_workers": 40}
try:
    CFG = {**DEFAULT, **json.loads(SETTINGS.read_text(encoding="utf-8"))}
except Exception:
    CFG = DEFAULT.copy()

def hidden_run(args, timeout=3):
    kw = {"capture_output": True, "text": True, "timeout": timeout}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(args, **kw)

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

def version_tuple(value):
    return tuple(int(x) for x in str(value).split(".")[:3])

class Lab(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP)
        self.geometry("1220x790")
        self.minsize(1000, 680)
        self.configure(bg="#050a08")
        self.devices, self.scanning = [], False
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background="#050a08", borderwidth=0)
        self.style.configure("TNotebook.Tab", background="#101b16", foreground="#8bffb2", padding=(13, 9), font=("Consolas", 9, "bold"))
        self.style.map("TNotebook.Tab", background=[("selected", "#174b2c")], foreground=[("selected", "#e1ffea")])
        # Initialize persistent storage before building pages that read it.
        self.init_db()
        self.build()
        self.write_log(f"{APP} v{VERSION} initialized.")
        self.write_log("Ready. Scan only networks you own or are authorized to assess.")
        self.animate()
        self.after(2500, self.check_updates)

    def build(self):
        top = tk.Frame(self, bg="#07110c", height=72)
        top.pack(fill="x"); top.pack_propagate(False)
        tk.Label(top, text="◈  FYRO_X3", font=("Consolas", 25, "bold"), fg="#65ff9b", bg="#07110c").pack(side="left", padx=22)
        tk.Label(top, text="SECRET LAB  /  DEFENSIVE SECURITY CONSOLE", font=("Consolas", 10), fg="#a2dcb5", bg="#07110c").pack(side="left", pady=24)
        self.status = tk.Label(top, text="● SYSTEM READY", font=("Consolas", 10, "bold"), fg="#65ff9b", bg="#07110c")
        self.status.pack(side="right", padx=22)
        body = tk.Frame(self, bg="#050a08"); body.pack(fill="both", expand=True, padx=14, pady=12)
        left = tk.Frame(body, bg="#08130d", width=285, highlightbackground="#16472b", highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, 12)); left.pack_propagate(False)
        tk.Label(left, text="NETWORK RADAR", font=("Consolas", 13, "bold"), fg="#73ffa5", bg="#08130d").pack(pady=(14, 4))
        self.radar = tk.Canvas(left, width=255, height=255, bg="#020704", highlightthickness=1, highlightbackground="#1b5b34")
        self.radar.pack(padx=12, pady=8)
        self.device_count = tk.Label(left, text="DISCOVERED DEVICES: 0", font=("Consolas", 10), fg="#a7e8bc", bg="#08130d")
        self.device_count.pack(pady=5)
        tk.Button(left, text="▶  START NETWORK SCAN", command=self.start_scan, bg="#174b2c", fg="#d9ffe4", activebackground="#236d40", relief="flat", font=("Consolas", 10, "bold"), pady=10).pack(fill="x", padx=14, pady=10)
        tk.Label(left, text="SECRET TERMINAL", font=("Consolas", 12, "bold"), fg="#73ffa5", bg="#08130d").pack(pady=(8, 4))
        self.terminal = tk.Text(left, height=13, bg="#020704", fg="#7dffa7", insertbackground="#7dffa7", font=("Consolas", 8), relief="flat", wrap="word")
        self.terminal.pack(fill="both", expand=True, padx=12, pady=(0, 12)); self.terminal.configure(state="disabled")
        right = tk.Frame(body, bg="#050a08"); right.pack(side="left", fill="both", expand=True)
        self.tabs = ttk.Notebook(right); self.tabs.pack(fill="both", expand=True)
        self.pages = {}
        names = ["Network Intelligence", "Cyber Defense", "Android Recovery Center", "Website Security", "Scam Investigation", "Security Monitoring", "Case Management"]
        for name in names:
            page = tk.Frame(self.tabs, bg="#09130e"); self.tabs.add(page, text=name); self.pages[name] = page
        self.network_page()
        self.info_page("Cyber Defense", "DEFENSIVE WORKSTATION CHECKLIST", "Review Windows Security status, firewall configuration, installed updates, and startup applications. No protections are disabled or changed automatically.")
        self.info_page("Android Recovery Center", "OWNER-AUTHORIZED RECOVERY", "Use the device manufacturer's official recovery process. Keep proof of ownership and back up available data. This module does not bypass screen locks or Factory Reset Protection.")
        self.info_page("Website Security", "AUTHORIZED WEBSITE REVIEW", "Only assess websites you own or have written permission to test. Review HTTPS, security headers, DNS records, and documented configuration. No exploitation or disruption.")
        self.info_page("Scam Investigation", "SAFE LINK TRIAGE", "Paste a URL to inspect its syntax and hostname locally. A syntax check cannot prove a site is safe or malicious. Never submit passwords to suspicious links.")
        self.info_page("Security Monitoring", "LOCAL SECURITY ACTIVITY", "This section records local scan events and case activity. It is not a full antivirus and does not replace Windows Defender.")
        self.cases_page()
        foot = tk.Frame(right, bg="#07110c"); foot.pack(fill="x", pady=(10, 0))
        tk.Label(foot, text=f"BUILD {VERSION}   •   LOCAL DEFENSIVE TOOL   •   ENGLISH UI", fg="#568b68", bg="#07110c", font=("Consolas", 9)).pack(side="left", padx=12, pady=8)
        tk.Button(foot, text="CHECK FOR UPDATES", command=self.check_updates, bg="#123820", fg="#9dffb9", relief="flat").pack(side="right", padx=10, pady=5)

    def panel(self, parent, title, desc):
        tk.Label(parent, text=title, font=("Consolas", 19, "bold"), fg="#70ffa0", bg="#09130e").pack(anchor="w", padx=24, pady=(24, 8))
        tk.Label(parent, text=desc, font=("Segoe UI", 11), fg="#b4cbbb", bg="#09130e", wraplength=780, justify="left").pack(anchor="w", padx=24, pady=(0, 18))

    def network_page(self):
        p = self.pages["Network Intelligence"]
        self.panel(p, "NETWORK INTELLIGENCE", "Discover responding devices on your current private IPv4 /24 network. Some devices may not respond to ping or reveal their names.")
        self.tree = ttk.Treeview(p, columns=("ip", "name", "mac", "state"), show="headings", height=16)
        for col, width in [("ip", 150), ("name", 240), ("mac", 220), ("state", 140)]:
            self.tree.heading(col, text=col.upper()); self.tree.column(col, width=width)
        self.tree.pack(fill="both", expand=True, padx=24, pady=10)

    def info_page(self, name, title, desc):
        p = self.pages[name]; self.panel(p, title, desc)
        if name == "Scam Investigation":
            ent = tk.Entry(p, bg="#020704", fg="#8dffb0", insertbackground="white", font=("Consolas", 12), relief="flat")
            ent.pack(fill="x", padx=24, pady=10, ipady=9)
            out = tk.Label(p, text="NO URL CHECKED YET.", fg="#b4cbbb", bg="#09130e", font=("Consolas", 10))
            out.pack(anchor="w", padx=24, pady=8)
            def check():
                from urllib.parse import urlparse
                raw = ent.get().strip(); parsed = urlparse(raw if "://" in raw else "https://" + raw)
                valid = bool(parsed.hostname and "." in parsed.hostname and not any(ch.isspace() for ch in raw))
                out.config(text="URL SYNTAX LOOKS VALID. NOT A SAFETY VERDICT." if valid else "INVALID OR INCOMPLETE URL SYNTAX.", fg="#70ffa0" if valid else "#ff9b75")
                self.write_log("URL syntax checked locally; no website contacted.")
            tk.Button(p, text="CHECK URL SYNTAX", command=check, bg="#174b2c", fg="white", relief="flat").pack(anchor="w", padx=24, pady=5)

    def cases_page(self):
        p = self.pages["Case Management"]
        self.panel(p, "CASE MANAGEMENT", "Create and retain local investigation notes. Data remains in your Windows user profile, outside the application folder.")
        self.case_list = tk.Listbox(p, bg="#020704", fg="#9dffb9", font=("Consolas", 10), relief="flat")
        self.case_list.pack(fill="both", expand=True, padx=24, pady=8)
        row = tk.Frame(p, bg="#09130e"); row.pack(anchor="w", padx=24, pady=8)
        tk.Button(row, text="NEW CASE", command=self.new_case, bg="#174b2c", fg="white", relief="flat", padx=18, pady=8).pack(side="left")
        tk.Button(row, text="REFRESH", command=self.refresh_cases, bg="#123820", fg="white", relief="flat", padx=18, pady=8).pack(side="left", padx=8)
        self.refresh_cases()

    def init_db(self):
        with sqlite3.connect(DB) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, title TEXT, notes TEXT, created TEXT)")

    def refresh_cases(self):
        self.case_list.delete(0, "end")
        with sqlite3.connect(DB) as conn:
            rows = conn.execute("SELECT id,title,created FROM cases ORDER BY id DESC").fetchall()
        for row in rows:
            self.case_list.insert("end", f"#{row[0]}  {row[1]}  |  {row[2]}")

    def new_case(self):
        title = simpledialog.askstring("New Case", "Case title:", parent=self)
        if not title: return
        notes = simpledialog.askstring("Case Notes", "Short notes:", parent=self) or ""
        with sqlite3.connect(DB) as conn:
            conn.execute("INSERT INTO cases(title,notes,created) VALUES(?,?,?)", (title, notes, time.strftime("%Y-%m-%d %H:%M")))
        self.refresh_cases(); self.write_log("New case saved to local case database.")

    def write_log(self, message):
        line = time.strftime("%H:%M:%S") + "  " + message
        def append():
            self.terminal.configure(state="normal"); self.terminal.insert("end", line + "\n"); self.terminal.see("end"); self.terminal.configure(state="disabled")
        if threading.current_thread() is threading.main_thread(): append()
        else: self.after(0, append)

    def start_scan(self):
        if self.scanning: return
        self.scanning = True; self.status.config(text="● SCANNING", fg="#ffd66b")
        self.write_log("Network discovery started.")
        threading.Thread(target=self.scan_worker, daemon=True).start()

    def scan_worker(self):
        try:
            ip = local_ip()
            if ip == "127.0.0.1": raise RuntimeError("No active network interface detected.")
            net = ipaddress.ip_network(ip + "/24", strict=False)
            self.write_log(f"Interface address identified: {ip} /24")
            found, threads = [], []
            lock = threading.Lock()
            def probe(addr):
                try:
                    args = ["ping", "-n", "1", "-w", str(CFG["scan_timeout_ms"]), str(addr)] if os.name == "nt" else ["ping", "-c", "1", "-W", "1", str(addr)]
                    if hidden_run(args, timeout=3).returncode == 0:
                        with lock: found.append(str(addr))
                except Exception: pass
            for addr in net.hosts():
                if str(addr) == ip: found.append(ip); continue
                t = threading.Thread(target=probe, args=(addr,), daemon=True); t.start(); threads.append(t)
            for t in threads: t.join()
            macs = {}
            try:
                arp = hidden_run(["arp", "-a"], timeout=4).stdout
                for line in arp.splitlines():
                    match = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]{17})", line)
                    if match: macs[match.group(1)] = match.group(2)
            except Exception: pass
            rows = []
            for addr in sorted(set(found), key=lambda x: tuple(map(int, x.split(".")))):
                try: name = socket.gethostbyaddr(addr)[0]
                except Exception: name = "Unknown"
                rows.append((addr, name, macs.get(addr, "Not in ARP cache"), "RESPONDING"))
            self.devices = rows
            self.after(0, self.show_devices, rows)
            self.write_log(f"Scan complete: {len(rows)} responding device(s).")
            self.write_log("Router DHCP client list may show more devices than this scan.")
        except Exception as exc:
            self.write_log("Scan error: " + str(exc))
        finally:
            self.scanning = False
            self.after(0, lambda: self.status.config(text="● SYSTEM READY", fg="#65ff9b"))

    def show_devices(self, rows):
        for item in self.tree.get_children(): self.tree.delete(item)
        for row in rows: self.tree.insert("", "end", values=row)
        self.device_count.config(text=f"DISCOVERED DEVICES: {len(rows)}")

    def animate(self):
        c = self.radar; c.delete("all"); cx = cy = 127
        for radius in (35, 70, 105, 120):
            c.create_oval(cx-radius, cy-radius, cx+radius, cy+radius, outline="#174b2c")
        c.create_line(cx, 7, cx, 247, fill="#123820"); c.create_line(7, cy, 247, cy, fill="#123820")
        angle = (time.time() * 1.4) % (2 * math.pi)
        c.create_line(cx, cy, cx+112*math.cos(angle), cy+112*math.sin(angle), fill="#65ff9b", width=2)
        for device in self.devices:
            try:
                last = int(device[0].split(".")[-1]); a = (last * .618) % (2*math.pi); radius = 25 + last % 80
                x, y = cx + radius*math.cos(a), cy + radius*math.sin(a)
                c.create_oval(x-3, y-3, x+3, y+3, fill="#8dffb0", outline="")
            except Exception: pass
        self.after(80, self.animate)

    def check_updates(self):
        url = str(CFG.get("update_manifest_url", MANIFEST)).strip()
        self.write_log("Checking official GitHub update manifest...")
        threading.Thread(target=self.update_worker, args=(url,), daemon=True).start()

    def update_worker(self, url):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FYRO-X3-Updater"})
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8-sig"))
            ver, download, sha = data["version"], data["download_url"], data["sha256"]
            if version_tuple(ver) <= version_tuple(VERSION):
                self.after(0, lambda: messagebox.showinfo("Updates", "You are using the latest published version."))
                self.write_log("No update available.")
                return
            if not download.startswith("https://github.com/zaro-store/FYRO_X3/releases/download/"):
                raise ValueError("Update source is not the official FYRO_X3 GitHub Releases host.")
            if not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
                raise ValueError("Update manifest SHA-256 is invalid or the first release is not published yet.")
            self.after(0, lambda: self.install_update(ver, download, sha))
        except Exception as exc:
            err = str(exc)
            self.after(0, lambda err=err: messagebox.showerror("Update check failed", err))
            self.write_log("Update check failed: " + str(exc))

    def install_update(self, version, url, expected_hash):
        if not getattr(sys, "frozen", False):
            messagebox.showinfo("Update available", f"Version {version} is available. Build the Windows EXE to test automatic installation.")
            return
        if not messagebox.askyesno("Update available", f"FYRO_X3 {version} is available. Download and install it now?"): return
        threading.Thread(target=self.download_update, args=(url, expected_hash), daemon=True).start()

    def download_update(self, url, expected_hash):
        try:
            self.write_log("Downloading official update...")
            req = urllib.request.Request(url, headers={"User-Agent": "FYRO-X3-Updater"})
            with urllib.request.urlopen(req, timeout=60) as response: blob = response.read()
            actual = hashlib.sha256(blob).hexdigest()
            if actual.lower() != expected_hash.lower(): raise ValueError("SHA-256 verification failed. Update rejected.")
            target = Path(sys.executable); new_file = target.with_suffix(".new.exe")
            new_file.write_bytes(blob)
            script = BASE / "apply_update.bat"
            script.write_text(
                '@echo off\r\n' +
                'setlocal\r\n' +
                'timeout /t 3 /nobreak >nul\r\n' +
                f'move /Y "{new_file}" "{target}" >nul\r\n' +
                f'if errorlevel 1 exit /b 1\r\n' +
                f'start "" "{target}"\r\n' +
                'del "%~f0"\r\n', encoding="utf-8"
            )
            subprocess.Popen(["cmd", "/c", str(script)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.after(0, self.destroy)
        except Exception as exc:
            err = str(exc)
            self.after(0, lambda err=err: messagebox.showerror("Update failed", err))
            self.write_log("Update failed: " + str(exc))

if __name__ == "__main__":
    Lab().mainloop()
