import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import socket, subprocess, threading, ipaddress, re, sqlite3, os, json, urllib.request, hashlib, sys, time, math, ssl
from pathlib import Path
from urllib.parse import urlparse

APP = "FYRO_X3 SECRET LAB"
VERSION = "3.0.0"
BG = "#030805"; PANEL = "#07130c"; PANEL2 = "#0a1b10"; GREEN = "#39ff68"; MUTED = "#8bb99a"; LINE = "#176331"; RED = "#ff5555"; AMBER = "#ffd166"
BASE = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "FYRO_X3_SECRET_LAB"
BASE.mkdir(parents=True, exist_ok=True)
DB = BASE / "fyro_cases.db"
SETTINGS = BASE / "settings.json"
MANIFEST = "https://raw.githubusercontent.com/zaro-store/FYRO_X3/main/update-manifest.json"
DEFAULT = {"update_manifest_url": MANIFEST, "scan_timeout_ms": 500}
try: CFG = {**DEFAULT, **json.loads(SETTINGS.read_text(encoding="utf-8"))}
except Exception: CFG = DEFAULT.copy()

def hidden_run(args, timeout=5):
    kw = {"capture_output": True, "text": True, "timeout": timeout}
    if os.name == "nt": kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(args, **kw)

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80)); return s.getsockname()[0]
    except Exception: return "127.0.0.1"
    finally: s.close()

def version_tuple(v): return tuple(int(x) for x in str(v).split(".")[:3])

class Lab(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP); self.geometry("1480x900"); self.minsize(1120, 740); self.configure(bg=BG)
        self.devices=[]; self.scanning=False; self.angle=0; self.current="Dashboard"
        self.style=ttk.Style(self); self.style.theme_use("clam")
        self.style.configure("Treeview", background="#041008", foreground="#c8f7d4", fieldbackground="#041008", rowheight=30, borderwidth=0, font=("Segoe UI",10))
        self.style.configure("Treeview.Heading", background="#102b18", foreground=GREEN, relief="flat", font=("Segoe UI",9,"bold"))
        self.style.map("Treeview", background=[("selected","#14552a")])
        self.init_db(); self.build(); self.navigate("Dashboard")
        self.log("FYRO_X3 SECRET LAB v"+VERSION+" initialized.")
        self.log("Ready. Use scanning tools only on networks you own or are authorized to assess.")
        self.animate(); self.after(3000,self.check_updates)

    def init_db(self):
        with sqlite3.connect(DB) as c:
            c.execute("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY,title TEXT NOT NULL,notes TEXT,created TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,event TEXT NOT NULL,created TEXT NOT NULL)")

    def build(self):
        self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(1,weight=1)
        top=tk.Frame(self,bg="#020603",height=82,highlightbackground=LINE,highlightthickness=1); top.grid(row=0,column=0,columnspan=2,sticky="nsew"); top.grid_propagate(False)
        brand=tk.Frame(top,bg="#020603"); brand.pack(side="left",padx=24)
        tk.Label(brand,text="◈ FYRO_X3",font=("Consolas",25,"bold"),fg="#f1fff4",bg="#020603").pack(anchor="w")
        tk.Label(brand,text="// SECRET LAB",font=("Consolas",10,"bold"),fg=GREEN,bg="#020603").pack(anchor="w")
        tk.Label(top,text="SECURE.  ANALYZE.  PROTECT.",font=("Consolas",12),fg=MUTED,bg="#020603").pack(side="left",padx=28)
        self.top_status=tk.Label(top,text="● SYSTEM READY",font=("Consolas",10,"bold"),fg=GREEN,bg="#020603"); self.top_status.pack(side="right",padx=24)
        self.version_label=tk.Label(top,text="v"+VERSION,font=("Consolas",10),fg=MUTED,bg="#020603"); self.version_label.pack(side="right",padx=12)
        side=tk.Frame(self,bg="#050e08",width=260,highlightbackground=LINE,highlightthickness=1); side.grid(row=1,column=0,sticky="ns"); side.grid_propagate(False)
        tk.Label(side,text="FYRO_X3",font=("Consolas",20,"bold"),fg=GREEN,bg="#050e08").pack(pady=(22,0))
        tk.Label(side,text="YOUR DIGITAL SHIELD",font=("Consolas",8),fg=MUTED,bg="#050e08").pack(pady=(0,20))
        self.nav={}
        entries=[("Dashboard","⌂"),("Network Intelligence","◎"),("Cyber Defense","⬡"),("Android Recovery Center","▣"),("Website Security","◉"),("Scam Investigation","⌕"),("Security Monitoring","▤"),("Case Management","▣"),("Device Reset & Recovery","↻"),("Malware Lab","⚗")]
        for name,ico in entries:
            b=tk.Button(side,text=f"  {ico}   {name}",anchor="w",command=lambda n=name:self.navigate(n),bg="#050e08",fg="#c6e9d0",activebackground="#104522",activeforeground="#ffffff",relief="flat",bd=0,font=("Segoe UI",10,"bold"),padx=14,pady=12)
            b.pack(fill="x",padx=8,pady=2); self.nav[name]=b
        tk.Frame(side,bg=LINE,height=1).pack(fill="x",side="bottom",padx=12,pady=(0,12))
        self.main=tk.Frame(self,bg=BG); self.main.grid(row=1,column=1,sticky="nsew",padx=16,pady=14); self.main.grid_columnconfigure(0,weight=1); self.main.grid_rowconfigure(0,weight=1)
        bottom=tk.Frame(self,bg="#020603",height=30); bottom.grid(row=2,column=0,columnspan=2,sticky="ew")
        tk.Label(bottom,text="FYRO_X3  //  LOCAL DEFENSIVE SECURITY WORKSTATION",fg="#679778",bg="#020603",font=("Consolas",8)).pack(side="left",padx=16,pady=6)
        tk.Button(bottom,text="CHECK UPDATES",command=self.check_updates,bg="#0d3519",fg=GREEN,relief="flat",font=("Consolas",8,"bold")).pack(side="right",padx=12,pady=3)

    def clear(self):
        for w in self.main.winfo_children(): w.destroy()

    def heading(self,title,subtitle):
        box=tk.Frame(self.main,bg=BG); box.pack(fill="x",pady=(4,16))
        tk.Label(box,text=title.upper(),font=("Consolas",22,"bold"),fg=GREEN,bg=BG).pack(anchor="w")
        tk.Label(box,text=subtitle,font=("Segoe UI",10),fg=MUTED,bg=BG).pack(anchor="w",pady=(5,0))

    def panel(self,parent,title=None):
        f=tk.Frame(parent,bg=PANEL,highlightbackground=LINE,highlightthickness=1)
        if title: tk.Label(f,text=title.upper(),font=("Consolas",10,"bold"),fg=GREEN,bg=PANEL).pack(anchor="w",padx=14,pady=(12,8))
        return f

    def label(self,parent,text,size=10,color="#d7f4df",font="Segoe UI",bold=False,**kw):
        return tk.Label(parent,text=text,font=(font,size,"bold" if bold else "normal"),fg=color,bg=kw.pop("bg",PANEL),**kw)

    def button(self,parent,text,command):
        return tk.Button(parent,text=text,command=command,bg="#104522",fg="#e6ffec",activebackground="#176b34",activeforeground="white",relief="flat",bd=0,font=("Segoe UI",9,"bold"),padx=14,pady=9,cursor="hand2")

    def navigate(self,name):
        self.current=name; self.clear()
        for n,b in self.nav.items(): b.configure(bg="#104522" if n==name else "#050e08",fg=GREEN if n==name else "#c6e9d0")
        if name=="Dashboard": self.dashboard()
        elif name=="Network Intelligence": self.network_page()
        elif name=="Cyber Defense": self.guided_page(name,"WINDOWS DEFENSE CENTER","Review your built-in Windows protections. FYRO never disables security controls or changes system settings automatically.",[("Open Windows Security",self.open_security),("Check Firewall",self.firewall_check),("Check Defender status",self.defender_check)])
        elif name=="Android Recovery Center": self.guided_page(name,"OWNER-AUTHORIZED ANDROID RECOVERY","Connect only a device you own or have permission to service. Use manufacturer recovery instructions. This tool does not bypass locks, accounts, or Factory Reset Protection.",[("Show ADB connection status",self.adb_check),("Recovery safety checklist",self.recovery_check)])
        elif name=="Website Security": self.website_page()
        elif name=="Scam Investigation": self.scam_page()
        elif name=="Security Monitoring": self.monitor_page()
        elif name=="Case Management": self.cases_page()
        elif name=="Device Reset & Recovery": self.guided_page(name,"DEVICE RESET & RECOVERY","Factory reset permanently removes local data. Back up first, confirm ownership, and follow the device maker's official steps. Account-lock bypass is not supported.",[("Open Windows Recovery",self.open_recovery),("Backup checklist",self.backup_check)])
        elif name=="Malware Lab": self.malware_page()

    def dashboard(self):
        self.heading("Command Center","Live overview of your local defensive workstation.")
        top=tk.Frame(self.main,bg=BG); top.pack(fill="x")
        for title,value,sub in [("NETWORK STATUS", "LOCAL", "Private network discovery"),("PROTECTION","CHECK", "Windows security status"),("CASES",str(self.case_count()),"Saved locally"),("LIVE ALERTS","0","No active FYRO alerts")]:
            p=self.panel(top); p.pack(side="left",fill="both",expand=True,padx=(0,10))
            self.label(p,title,9,GREEN,"Consolas",True).pack(anchor="w",padx=14,pady=(12,4))
            self.label(p,value,22,"#f1fff4","Consolas",True).pack(anchor="w",padx=14)
            self.label(p,sub,8,MUTED).pack(anchor="w",padx=14,pady=(0,12))
        row=tk.Frame(self.main,bg=BG); row.pack(fill="both",expand=True,pady=14)
        radar=self.panel(row,"NETWORK RADAR"); radar.pack(side="left",fill="both",expand=True,padx=(0,10))
        self.radar=tk.Canvas(radar,bg="#020704",height=310,highlightthickness=0); self.radar.pack(fill="both",expand=True,padx=12,pady=8)
        right=tk.Frame(row,bg=BG); right.pack(side="left",fill="both",expand=True)
        status=self.panel(right,"SYSTEM PROTECTION"); status.pack(fill="x",pady=(0,10))
        self.label(status,"WINDOWS DEFENDER  •  FIREWALL",12,"#eaffef","Segoe UI",True).pack(anchor="w",padx=16,pady=(12,4))
        self.label(status,"Use Cyber Defense to inspect built-in protection status.",9,MUTED).pack(anchor="w",padx=16,pady=(0,12))
        tools=self.panel(right,"QUICK ACCESS"); tools.pack(fill="both",expand=True)
        for n,cmd in [("START NETWORK SCAN",self.start_scan),("MALWARE FILE TRIAGE",lambda:self.navigate("Malware Lab")),("CREATE INVESTIGATION CASE",self.new_case),("OPEN SECURITY MONITOR",lambda:self.navigate("Security Monitoring"))]:
            self.button(tools,n,cmd).pack(fill="x",padx=14,pady=5)
        term=self.panel(self.main,"FYRO_X3 TERMINAL"); term.pack(fill="x")
        self.terminal=tk.Text(term,height=7,bg="#020704",fg="#70ff91",insertbackground=GREEN,font=("Consolas",9),relief="flat",wrap="word")
        self.terminal.pack(fill="x",padx=12,pady=(0,12)); self.terminal.configure(state="disabled")
        for line in self.recent_events(): self.terminal.insert("end",line+"\n")
        self.terminal.configure(state="disabled")

    def log(self,msg):
        line=time.strftime("%H:%M:%S")+"  "+msg
        try:
            with sqlite3.connect(DB) as c: c.execute("INSERT INTO events(event,created) VALUES(?,?)",(msg,time.strftime("%Y-%m-%d %H:%M:%S")))
        except Exception: pass
        if hasattr(self,"terminal") and self.current=="Dashboard":
            self.terminal.configure(state="normal"); self.terminal.insert("end",line+"\n"); self.terminal.see("end"); self.terminal.configure(state="disabled")

    def recent_events(self):
        with sqlite3.connect(DB) as c: rows=c.execute("SELECT event,created FROM events ORDER BY id DESC LIMIT 7").fetchall()
        return [f"{r[1][-8:]}  {r[0]}" for r in reversed(rows)]

    def case_count(self):
        with sqlite3.connect(DB) as c: return c.execute("SELECT COUNT(*) FROM cases").fetchone()[0]

    def network_page(self):
        self.heading("Network Intelligence","Discover responding devices on your current private IPv4 /24 network.")
        bar=tk.Frame(self.main,bg=BG); bar.pack(fill="x",pady=(0,10))
        self.button(bar,"▶  START AUTHORIZED SCAN",self.start_scan).pack(side="left")
        self.net_status=self.label(bar,"Idle • current LAN only",9,MUTED,bg=BG); self.net_status.pack(side="left",padx=16)
        p=self.panel(self.main,"DISCOVERED DEVICES"); p.pack(fill="both",expand=True)
        self.tree=ttk.Treeview(p,columns=("ip","name","mac","state"),show="headings")
        for col,width in [("ip",160),("name",280),("mac",230),("state",140)]: self.tree.heading(col,text=col.upper()); self.tree.column(col,width=width)
        self.tree.pack(fill="both",expand=True,padx=12,pady=12)

    def start_scan(self):
        if self.scanning: return
        self.scanning=True; self.top_status.config(text="● SCANNING",fg=AMBER); self.log("Authorized local network discovery started.")
        threading.Thread(target=self.scan_worker,daemon=True).start()

    def scan_worker(self):
        try:
            ip=local_ip()
            if ip=="127.0.0.1": raise RuntimeError("No active network interface detected.")
            net=ipaddress.ip_network(ip+"/24",strict=False); found=[ip]
            # Bounded workers avoid creating hundreds of simultaneous processes.
            from concurrent.futures import ThreadPoolExecutor,as_completed
            def probe(addr):
                args=["ping","-n","1","-w",str(CFG["scan_timeout_ms"]),str(addr)] if os.name=="nt" else ["ping","-c","1","-W","1",str(addr)]
                try: return str(addr) if hidden_run(args,3).returncode==0 else None
                except Exception: return None
            with ThreadPoolExecutor(max_workers=32) as pool:
                futures=[pool.submit(probe,a) for a in net.hosts() if str(a)!=ip]
                for f in as_completed(futures):
                    result=f.result()
                    if result: found.append(result)
            macs={}
            try:
                for line in hidden_run(["arp","-a"],4).stdout.splitlines():
                    m=re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]{17})",line)
                    if m: macs[m.group(1)]=m.group(2)
            except Exception: pass
            rows=[]
            for addr in sorted(set(found),key=lambda x:tuple(map(int,x.split(".")))):
                try: host=socket.gethostbyaddr(addr)[0]
                except Exception: host="Unknown"
                rows.append((addr,host,macs.get(addr,"Not in ARP cache"),"RESPONDING"))
            self.devices=rows; self.after(0,self.show_devices,rows); self.log(f"Scan complete: {len(rows)} responding device(s).")
            self.log("Ping filtering may hide devices; router DHCP list can be more complete.")
        except Exception as e: self.log("Scan error: "+str(e))
        finally:
            self.scanning=False; self.after(0,lambda:self.top_status.config(text="● SYSTEM READY",fg=GREEN))

    def show_devices(self,rows):
        if hasattr(self,"tree") and self.current=="Network Intelligence":
            for x in self.tree.get_children(): self.tree.delete(x)
            for r in rows: self.tree.insert("","end",values=r)
        if hasattr(self,"net_status") and self.current=="Network Intelligence": self.net_status.config(text=f"{len(rows)} responding device(s)")

    def guided_page(self,name,title,desc,actions):
        self.heading(name,desc)
        p=self.panel(self.main,title); p.pack(fill="x",pady=8)
        for text,cmd in actions: self.button(p,text,cmd).pack(anchor="w",padx=18,pady=7)
        note=self.panel(self.main,"SAFETY NOTICE"); note.pack(fill="x",pady=10)
        self.label(note,"This module provides safe checks and guided workflows. It does not bypass access controls, exploit devices, or make destructive changes.",10,MUTED,wraplength=850,justify="left").pack(anchor="w",padx=18,pady=16)

    def open_security(self):
        try: os.startfile("windowsdefender:")
        except Exception: messagebox.showinfo("Windows Security","Open Windows Security from Start > Settings > Privacy & security > Windows Security.")
        self.log("Opened Windows Security entry point.")

    def firewall_check(self):
        try:
            r=hidden_run(["netsh","advfirewall","show","allprofiles","state"],5)
            messagebox.showinfo("Firewall status",r.stdout[:3000] or r.stderr)
            self.log("Read Windows Firewall profile status.")
        except Exception as e: messagebox.showerror("Check failed",str(e))

    def defender_check(self):
        try:
            r=hidden_run(["powershell","-NoProfile","-Command","Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | Format-List"],10)
            messagebox.showinfo("Defender status",r.stdout[:3000] or r.stderr)
            self.log("Read Windows Defender status.")
        except Exception as e: messagebox.showerror("Check failed",str(e))

    def adb_check(self):
        try:
            r=hidden_run(["adb","devices"],8); messagebox.showinfo("ADB devices",r.stdout or r.stderr or "No ADB output.")
            self.log("Checked authorized ADB device connection.")
        except FileNotFoundError: messagebox.showwarning("ADB unavailable","Android Platform Tools (ADB) are not installed or not on PATH.")
        except Exception as e: messagebox.showerror("ADB check failed",str(e))

    def recovery_check(self):
        messagebox.showinfo("Recovery checklist","1. Confirm device ownership.\n2. Back up accessible files.\n3. Confirm the Google/Samsung account credentials.\n4. Follow the manufacturer's official recovery instructions.\n5. Never attempt account-lock bypass.")
        self.log("Displayed Android recovery safety checklist.")

    def open_recovery(self):
        try: os.startfile("ms-settings:recovery")
        except Exception: messagebox.showinfo("Recovery","Open Settings > System > Recovery.")
        self.log("Opened Windows Recovery settings.")

    def backup_check(self):
        messagebox.showinfo("Before reset","Back up files, photos, browser data, and recovery keys. Keep the device charged. Confirm you know the account credentials needed after reset. A reset erases local data.")
        self.log("Displayed reset backup checklist.")

    def website_page(self):
        self.heading("Website Security","Read-only checks for a website you own or are authorized to review.")
        p=self.panel(self.main,"BASIC HTTPS & RESPONSE REVIEW"); p.pack(fill="x")
        self.web_entry=tk.Entry(p,bg="#020704",fg="#d8ffe2",insertbackground=GREEN,font=("Consolas",11),relief="flat")
        self.web_entry.pack(fill="x",padx=16,pady=12,ipady=9)
        self.button(p,"RUN SAFE REVIEW",self.website_check).pack(anchor="w",padx=16,pady=(0,12))
        self.web_out=tk.Text(self.main,height=16,bg="#020704",fg="#a9e9b9",font=("Consolas",9),relief="flat",wrap="word")
        self.web_out.pack(fill="both",expand=True,pady=12)

    def website_check(self):
        raw=self.web_entry.get().strip(); parsed=urlparse(raw if "://" in raw else "https://"+raw)
        if not parsed.hostname or any(ch.isspace() for ch in raw):
            messagebox.showwarning("Invalid address","Enter a valid website hostname."); return
        host=parsed.hostname
        def worker():
            lines=[f"HOST: {host}","Scope: read-only request; no crawling or exploitation."]
            try:
                req=urllib.request.Request("https://"+host,headers={"User-Agent":"FYRO_X3-SafeReview/3.0"})
                with urllib.request.urlopen(req,timeout=8,context=ssl.create_default_context()) as r:
                    lines += [f"HTTPS: connected","HTTP STATUS: {r.status}"]
                    for h in ["Strict-Transport-Security","Content-Security-Policy","X-Content-Type-Options","X-Frame-Options","Referrer-Policy"]:
                        lines.append(f"{h}: {r.headers.get(h,'NOT PRESENT')}")
            except Exception as e: lines.append("HTTPS REVIEW ERROR: "+str(e))
            self.after(0,lambda:self.show_web_result("\n".join(lines)))
        threading.Thread(target=worker,daemon=True).start(); self.log("Started read-only website header review for "+host)

    def show_web_result(self,text):
        if self.current=="Website Security":
            self.web_out.delete("1.0","end"); self.web_out.insert("end",text)

    def scam_page(self):
        self.heading("Scam Investigation","Local URL triage. A valid URL is not proof that a website is trustworthy.")
        p=self.panel(self.main,"URL TRIAGE"); p.pack(fill="x")
        self.scam_entry=tk.Entry(p,bg="#020704",fg="#d8ffe2",insertbackground=GREEN,font=("Consolas",11),relief="flat")
        self.scam_entry.pack(fill="x",padx=16,pady=12,ipady=9)
        self.button(p,"ANALYZE URL FORMAT",self.scam_check).pack(anchor="w",padx=16,pady=(0,12))
        self.scam_out=self.label(self.main,"No URL analyzed.",10,MUTED,bg=BG,justify="left"); self.scam_out.pack(anchor="w",pady=16)

    def scam_check(self):
        raw=self.scam_entry.get().strip(); parsed=urlparse(raw if "://" in raw else "https://"+raw)
        host=parsed.hostname or ""; suspicious=[]
        if not host or "." not in host: suspicious.append("Malformed hostname")
        if host and (host.startswith("xn--") or ".xn--" in host): suspicious.append("Punycode hostname: inspect carefully")
        if host and re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}",host): suspicious.append("IP-address URL")
        if "@" in raw: suspicious.append("Contains @ character")
        if len(host)>50: suspicious.append("Unusually long hostname")
        result="\n".join(["HOST: "+(host or "not detected"),"FORMAT: "+("VALID-LOOKING" if host and "." in host else "INVALID"),"NOTES: "+("; ".join(suspicious) if suspicious else "No simple format flags detected."),"VERDICT: UNKNOWN. This check cannot establish whether a site is safe."])
        self.scam_out.config(text=result,fg=AMBER if suspicious else MUTED); self.log("Performed local URL-format triage; no reputation verdict made.")

    def monitor_page(self):
        self.heading("Security Monitoring","FYRO local event history. This is not a full antivirus or continuous endpoint detection system.")
        p=self.panel(self.main,"RECENT ACTIVITY"); p.pack(fill="both",expand=True)
        box=tk.Text(p,bg="#020704",fg="#9debb0",font=("Consolas",9),relief="flat")
        box.pack(fill="both",expand=True,padx=12,pady=12)
        for line in self.recent_events(): box.insert("end",line+"\n")
        self.button(p,"REFRESH ACTIVITY",lambda:self.navigate("Security Monitoring")).pack(anchor="w",padx=12,pady=(0,12))

    def cases_page(self):
        self.heading("Case Management","Create and retain local investigation notes on this Windows account.")
        p=self.panel(self.main,"LOCAL CASE REGISTER"); p.pack(fill="both",expand=True)
        self.case_tree=ttk.Treeview(p,columns=("id","title","created"),show="headings")
        for col,w in [("id",70),("title",420),("created",220)]: self.case_tree.heading(col,text=col.upper()); self.case_tree.column(col,width=w)
        self.case_tree.pack(fill="both",expand=True,padx=12,pady=12)
        row=tk.Frame(p,bg=PANEL); row.pack(anchor="w",padx=12,pady=(0,12))
        self.button(row,"+ NEW CASE",self.new_case).pack(side="left")
        self.button(row,"REFRESH",self.refresh_cases).pack(side="left",padx=8)
        self.button(row,"VIEW NOTES",self.view_case).pack(side="left")
        self.refresh_cases()

    def refresh_cases(self):
        if not hasattr(self,"case_tree"): return
        for x in self.case_tree.get_children(): self.case_tree.delete(x)
        with sqlite3.connect(DB) as c: rows=c.execute("SELECT id,title,created FROM cases ORDER BY id DESC").fetchall()
        for r in rows: self.case_tree.insert("","end",values=r)

    def new_case(self):
        title=simpledialog.askstring("New case","Case title:",parent=self)
        if not title: return
        notes=simpledialog.askstring("Case notes","Short notes:",parent=self) or ""
        with sqlite3.connect(DB) as c: c.execute("INSERT INTO cases(title,notes,created) VALUES(?,?,?)",(title.strip(),notes,time.strftime("%Y-%m-%d %H:%M")))
        self.log("New investigation case saved."); self.refresh_cases()
        if self.current=="Dashboard": self.navigate("Dashboard")

    def view_case(self):
        selected=self.case_tree.selection()
        if not selected: messagebox.showinfo("Case notes","Select a case first."); return
        cid=self.case_tree.item(selected[0],"values")[0]
        with sqlite3.connect(DB) as c: row=c.execute("SELECT title,notes,created FROM cases WHERE id=?",(cid,)).fetchone()
        messagebox.showinfo(row[0],f"Created: {row[2]}\n\n{row[1] or 'No notes.'}")

    def malware_page(self):
        self.heading("Malware Lab","Safe local file triage. Files are read as data only; nothing is executed, modified, or uploaded.")
        p=self.panel(self.main,"STATIC FILE INSPECTION"); p.pack(fill="x")
        self.file_label=self.label(p,"No file selected.",9,MUTED); self.file_label.pack(anchor="w",padx=16,pady=8)
        row=tk.Frame(p,bg=PANEL); row.pack(anchor="w",padx=16,pady=(0,14))
        self.button(row,"SELECT FILE & ANALYZE",self.select_malware_file).pack(side="left")
        self.button(row,"CLEAR",lambda:self.mal_out.delete("1.0","end")).pack(side="left",padx=8)
        self.mal_out=tk.Text(self.main,height=18,bg="#020704",fg="#a9e9b9",font=("Consolas",9),relief="flat",wrap="word")
        self.mal_out.pack(fill="both",expand=True,pady=12)
        note=self.panel(self.main,"LAB SAFETY"); note.pack(fill="x")
        self.label(note,"No malware generation, execution, persistence, spreading, credential access, or evasion. Static metadata and SHA-256 only.",9,MUTED).pack(anchor="w",padx=16,pady=12)

    def select_malware_file(self):
        path=filedialog.askopenfilename(title="Choose a file for static inspection")
        if not path: return
        self.file_label.config(text=Path(path).name)
        try:
            p=Path(path); size=p.stat().st_size; h=hashlib.sha256(); sample=b""
            with p.open("rb") as f:
                sample=f.read(1024*1024); h.update(sample)
                for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
            strings=re.findall(rb"[ -~]{6,}",sample)
            out=[f"FILE: {p.name}",f"SIZE: {size:,} bytes",f"SHA-256: {h.hexdigest()}",f"FIRST-MEGABYTE ASCII STRINGS: {len(strings)}","", "SAMPLE STRINGS (first 30):"]
            out += [x.decode("ascii","replace")[:180] for x in strings[:30]]
            out += ["","NOTE: Hashes and strings do not prove a file is malicious or safe."]
            self.mal_out.delete("1.0","end"); self.mal_out.insert("end","\n".join(out)); self.log("Static file triage completed: "+p.name)
        except Exception as e: messagebox.showerror("File analysis failed",str(e))

    def animate(self):
        if hasattr(self,"radar") and self.current=="Dashboard":
            c=self.radar; w=max(c.winfo_width(),300); h=max(c.winfo_height(),260); c.delete("all")
            cx=w/2; cy=h/2; r=min(w,h)*.40
            for k in (0.25,0.5,0.75,1):
                c.create_oval(cx-r*k,cy-r*k,cx+r*k,cy+r*k,outline="#15532a")
            c.create_line(cx-r,cy,cx+r,cy,fill="#123d22"); c.create_line(cx,cy-r,cx,cy+r,fill="#123d22")
            a=self.angle; x=cx+r*math.cos(a); y=cy+r*math.sin(a)
            c.create_line(cx,cy,x,y,fill=GREEN,width=2)
            c.create_oval(cx-4,cy-4,cx+4,cy+4,fill=GREEN,outline="")
            for i,d in enumerate(self.devices[:18]):
                q=(i*2.399)%6.28; rr=r*(.25+(i%5)*.14)
                px,py=cx+rr*math.cos(q),cy+rr*math.sin(q); c.create_oval(px-3,py-3,px+3,py+3,fill=GREEN,outline="")
            self.angle=(self.angle+.055)%(math.pi*2)
        self.after(70,self.animate)

    def check_updates(self):
        url=str(CFG.get("update_manifest_url",MANIFEST)).strip()
        self.log("Checking official GitHub update manifest.")
        threading.Thread(target=self.update_worker,args=(url,),daemon=True).start()

    def update_worker(self,url):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"FYRO-X3-Updater"})
            with urllib.request.urlopen(req,timeout=15) as r: data=json.loads(r.read().decode("utf-8-sig"))
            ver,download,sha=data["version"],data["download_url"],data["sha256"]
            if version_tuple(ver)<=version_tuple(VERSION):
                self.after(0,lambda:messagebox.showinfo("Updates","You are using the latest published version.")); self.log("No update available."); return
            if not download.startswith("https://github.com/zaro-store/FYRO_X3/releases/download/") or not re.fullmatch(r"[0-9a-fA-F]{64}",sha): raise ValueError("Untrusted update manifest.")
            self.after(0,lambda:self.install_update(ver,download,sha))
        except Exception as e:
            err=str(e); self.after(0,lambda err=err:messagebox.showerror("Update check failed",err)); self.log("Update check failed: "+err)

    def install_update(self,version,url,expected):
        if not getattr(sys,"frozen",False):
            messagebox.showinfo("Update available",f"Version {version} is available. Run the updated installer build to upgrade."); return
        if not messagebox.askyesno("Update available",f"FYRO_X3 {version} is available. Install now?"): return
        threading.Thread(target=self.download_update,args=(url,expected),daemon=True).start()

    def download_update(self,url,expected):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"FYRO-X3-Updater"})
            with urllib.request.urlopen(req,timeout=60) as r: blob=r.read()
            if hashlib.sha256(blob).hexdigest().lower()!=expected.lower(): raise ValueError("SHA-256 verification failed.")
            target=Path(sys.executable); new=target.with_suffix(".new.exe"); new.write_bytes(blob)
            script=BASE/"apply_update.bat"
            script.write_text('@echo off\r\ntimeout /t 3 /nobreak >nul\r\n'+f'move /Y "{new}" "{target}" >nul\r\nif errorlevel 1 exit /b 1\r\nstart "" "{target}"\r\ndel "%~f0"\r\n',encoding="utf-8")
            subprocess.Popen(["cmd","/c",str(script)],creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)); self.after(0,self.destroy)
        except Exception as e:
            err=str(e); self.after(0,lambda err=err:messagebox.showerror("Update failed",err)); self.log("Update failed: "+err)

if __name__=="__main__": Lab().mainloop()
