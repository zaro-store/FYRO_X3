from flask import Flask, request, redirect, url_for, session, render_template_string, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from pathlib import Path
import sqlite3, os, secrets, time, socket, ipaddress, subprocess, platform, hashlib, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parent
DATA = Path.home() / ".fyro_x3"
DATA.mkdir(exist_ok=True)
DB = DATA / "fyro.db"
SECRET_FILE = DATA / "session.key"
if not SECRET_FILE.exists():
    SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
app = Flask(__name__)
app.secret_key = SECRET_FILE.read_text(encoding="utf-8")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=12*1024*1024)

SECTIONS = [
 ("dashboard","Command Center","Live overview","◈"),
 ("network","Network Intelligence","Authorized local discovery","⌁"),
 ("defense","Cyber Defense","Windows protection checks","⬡"),
 ("android","Android Recovery Center","Owner-authorized device diagnostics","▣"),
 ("website","Website Security","Read-only web checks","◎"),
 ("scam","Scam Investigation","URL and message triage","⌕"),
 ("monitor","Security Monitoring","Local event timeline","▤"),
 ("cases","Case Management","Investigation workspace","▣"),
 ("recovery","Device Reset & Recovery","Safe recovery guidance","↻"),
 ("malware","Malware Analysis Lab","Static file analysis","⚗"),
 ("robotics","Robot Programming Lab","Arduino, ESP32 and robotics","⌘"),
 ("virus","Virus Research Lab","Defensive malware research","⛨"),
]
NAMES = {x[0]:x[1] for x in SECTIONS}

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, password TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, created TEXT NOT NULL, section TEXT NOT NULL, message TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, title TEXT NOT NULL, notes TEXT NOT NULL, created TEXT NOT NULL)")
    c.commit(); return c

def log(section, message):
    c=db(); c.execute("INSERT INTO events(created,section,message) VALUES(?,?,?)",(time.strftime("%Y-%m-%d %H:%M:%S"),section,message)); c.commit(); c.close()

def setup_needed():
    c=db(); n=c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]; c.close(); return n==0

def page(title, subtitle, body, active="dashboard"):
    if active not in ("dashboard", "network", "virus"):
        body += '<section class="panel terminal-panel"><div class="panel-head">' + title.upper() + ' TERMINAL <i>FYRO SAFE COMMAND INTERFACE</i></div><div class="terminal" id="terminal"><div>[SYSTEM] ' + title + ' workspace initialized.</div><div>[READY] Type help for available safe commands.</div></div><form class="command" onsubmit="runCommand(event,\'' + active + '\')"><b>fyro@' + active + ':~$</b><input id="cmd-' + active + '" autocomplete="off" placeholder="help"><button>EXECUTE</button></form></section>'
    return render_template_string(TEMPLATE, title=title, subtitle=subtitle, body=body, active=active, sections=SECTIONS, setup=setup_needed(), session_owner=True, error="")

LOGIN = """
<div class="auth-wrap"><div class="auth-card"><div class="sigil">⛨</div><div class="eyebrow">FYRO_X3 // PRIVATE ACCESS</div>
<h1>{{ 'INITIALIZE YOUR LAB' if setup else 'AUTHENTICATION REQUIRED' }}</h1>
<p>{{ 'Create the owner password. It is stored as a secure hash on this computer.' if setup else 'Local owner access only.' }}</p>
<form method="post"><label>OWNER PASSWORD</label><input name="password" type="password" minlength="12" required autocomplete="new-password" placeholder="At least 12 characters">
{% if setup %}<label>CONFIRM PASSWORD</label><input name="confirm" type="password" minlength="12" required>{% endif %}
<button class="primary wide">{{ 'CREATE PRIVATE ACCESS' if setup else 'UNLOCK FYRO_X3' }}</button></form><small>Runs locally on this PC. Do not expose the server to the public internet.</small></div></div>
"""

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        pw=request.form.get("password","")
        c=db()
        if setup_needed():
            if len(pw)<12 or pw!=request.form.get("confirm",""):
                c.close(); return render_template_string(LOGIN,setup=True,error="Passwords must match and contain at least 12 characters.")
            c.execute("INSERT INTO users(password) VALUES(?)",(generate_password_hash(pw),)); c.commit(); c.close()
            session.clear(); session["owner"]=True; log("Access","Owner password initialized"); return redirect(url_for("home"))
        row=c.execute("SELECT password FROM users LIMIT 1").fetchone(); c.close()
        if row and check_password_hash(row["password"],pw):
            session.clear(); session["owner"]=True; log("Access","Owner authenticated"); return redirect(url_for("home"))
        return render_template_string(LOGIN,setup=False,error="Invalid password.")
    return render_template_string(LOGIN,setup=setup_needed(),error="")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.before_request
def gate():
    if request.endpoint not in ("login","static") and not session.get("owner"):
        return redirect(url_for("login"))

@app.route("/")
def home():
    return redirect(url_for("section",name="dashboard"))

@app.route("/lab/<name>")
def section(name):
    if name not in NAMES: return redirect(url_for("home"))
    title=NAMES[name]
    bodies={
    "dashboard":"""<div class="stats"><div class="stat"><span>LAB STATUS</span><b>ONLINE</b><small>Local workstation</small></div><div class="stat"><span>NETWORK NODES</span><b id="nodeCount">--</b><small>Last authorized scan</small></div><div class="stat"><span>OPEN CASES</span><b>{{ cases }}</b><small>Stored locally</small></div><div class="stat"><span>SECURITY EVENTS</span><b>{{ events }}</b><small>Local activity log</small></div></div>
<div class="grid2"><section class="panel radar-panel"><div class="panel-head"><span>LOCAL NETWORK RADAR</span><i>LIVE VISUALIZER</i></div><canvas id="radar" width="620" height="430"></canvas><div class="radar-foot"><span class="pulse"></span> RADAR IDLE <button class="mini" onclick="scanNetwork()">START AUTHORIZED SCAN</button></div></section><section class="panel"><div class="panel-head">SYSTEM TELEMETRY</div><div class="telemetry"><div><span>HOST</span><b id="hostName">LOCAL HOST</b></div><div><span>PLATFORM</span><b>{{ platform }}</b></div><div><span>ACCESS MODE</span><b>OWNER / LOCAL</b></div><div><span>NETWORK SCOPE</span><b>PRIVATE LAN ONLY</b></div></div><div class="notice">FYRO is a defensive workstation. Browser-based modules cannot directly control every Windows, Android, Bluetooth or USB device.</div></section></div>
<section class="panel terminal-panel"><div class="panel-head">COMMAND TERMINAL <i>FYRO CORE / SAFE COMMANDS</i></div><div class="terminal" id="terminal"><div>[SYSTEM] FYRO_X3 secure session initialized.</div><div>[READY] Type help to view available lab commands.</div></div><form class="command" onsubmit="runCommand(event,'dashboard')"><b>fyro@core:~$</b><input id="cmd-dashboard" autocomplete="off" placeholder="help"><button>EXECUTE</button></form></section>""",
    "network":"""<div class="notice">Discovery is limited to your current private IPv4 /24 network. It may miss sleeping devices, devices blocking ping, and devices not on this LAN. Nearby Bluetooth discovery is not the same as Wi-Fi/LAN discovery.</div><div class="toolbar"><button class="primary" onclick="scanNetwork()">⌁ START LOCAL SCAN</button><span id="scanStatus">STANDING BY</span></div><section class="panel"><div class="panel-head">DISCOVERED NETWORK NODES <i id="scanCount">0 NODES</i></div><div class="table-wrap"><table><thead><tr><th>IP ADDRESS</th><th>HOSTNAME</th><th>MAC ADDRESS</th><th>STATUS</th></tr></thead><tbody id="devices"><tr><td colspan="4">No scan data yet.</td></tr></tbody></table></div></section><section class="panel terminal-panel"><div class="panel-head">NETWORK TERMINAL</div><div class="terminal" id="terminal"><div>[NET] Scope: current private IPv4 /24 only.</div></div><form class="command" onsubmit="runCommand(event,'network')"><b>fyro@network:~$</b><input id="cmd-network" placeholder="help"><button>EXECUTE</button></form></section>""",
    "defense":"""<div class="notice">Read-only checks only. FYRO will never disable Defender, Firewall, or other security controls.</div><div class="action-grid"><button onclick="apiAction('defender')">CHECK MICROSOFT DEFENDER</button><button onclick="apiAction('firewall')">CHECK WINDOWS FIREWALL</button><button onclick="apiAction('security')">OPEN WINDOWS SECURITY</button></div><pre class="output" id="actionOutput">Awaiting diagnostic request...</pre>""",
    "android":"""<div class="notice">Connect only devices you own or are authorized to service. No lock, account, or Factory Reset Protection bypass.</div><div class="action-grid"><button onclick="apiAction('adb')">CHECK ADB CONNECTION</button><button onclick="apiAction('android_guide')">RECOVERY CHECKLIST</button></div><pre class="output" id="actionOutput">ADB is an optional local diagnostic. Install Android Platform Tools separately.</pre>""",
    "website":"""<div class="notice">Read-only HTTPS header review for a website you own or have permission to assess. No exploitation or crawling.</div><div class="input-row"><input id="websiteUrl" placeholder="https://your-domain.example"><button class="primary" onclick="apiAction('website')">RUN SAFE REVIEW</button></div><pre class="output" id="actionOutput">Waiting for a target URL...</pre>""",
    "scam":"""<div class="notice">Format heuristics only. This cannot confirm whether a link, sender, or offer is legitimate.</div><div class="input-row"><input id="scamUrl" placeholder="Paste a suspicious URL"><button class="primary" onclick="apiAction('scam')">TRIAGE URL</button></div><pre class="output" id="actionOutput">No URL analyzed.</pre>""",
    "monitor":"""<div class="toolbar"><button class="primary" onclick="location.reload()">REFRESH EVENT STREAM</button></div><section class="panel"><div class="panel-head">LOCAL SECURITY EVENT STREAM</div><div class="event-list">{% for e in event_rows %}<div class="event"><time>{{e.created}}</time><b>{{e.section}}</b><span>{{e.message}}</span></div>{% else %}<div class="empty">No events recorded.</div>{% endfor %}</div></section><div class="notice">This is FYRO's own activity log, not a full antivirus or endpoint detection system.</div>""",
    "cases":"""<section class="panel"><div class="panel-head">INVESTIGATION CASEBOOK</div><form class="case-form" method="post" action="/case"><input name="title" required placeholder="Case title"><textarea name="notes" placeholder="Investigation notes"></textarea><button class="primary">CREATE CASE</button></form><div class="event-list">{% for c in case_rows %}<div class="event"><time>#{{c.id}} · {{c.created}}</time><b>{{c.title}}</b><span>{{c.notes}}</span></div>{% else %}<div class="empty">No cases created.</div>{% endfor %}</div></section>""",
    "recovery":"""<div class="notice warning">A factory reset erases local data. Back up first and confirm you know the account credentials required after reset.</div><section class="panel"><div class="panel-head">SAFE RECOVERY WORKFLOW</div><ol class="checklist"><li>Confirm device ownership and exact model.</li><li>Back up photos, files, authenticator access and recovery keys.</li><li>Verify the Google, Samsung, Apple or Windows account credentials.</li><li>Use the manufacturer's official recovery procedure.</li><li>Never use unofficial lock or account bypass tools.</li></ol></section>""",
    "malware":"""<div class="notice">Static analysis only. Uploaded files are processed in memory, not executed or stored. Maximum file size: 12 MB.</div><section class="panel"><div class="panel-head">STATIC FILE TRIAGE</div><form id="fileForm" class="input-row"><input type="file" name="sample" required><button class="primary">ANALYZE SAMPLE</button></form><pre class="output" id="actionOutput">SHA-256, file size, type and printable strings will appear here.</pre></section>""",
    "robotics":"""<div class="notice">Write and inspect robot firmware examples. This browser editor does not compile, flash, or connect to hardware by itself.</div><div class="robot-layout"><section class="panel"><div class="panel-head">BOARD PROFILE</div><select id="board"><option>Arduino Uno</option><option>ESP32</option><option>Arduino Nano</option></select><div class="action-grid vertical"><button onclick="loadRobot('blink')">LED BLINK TEMPLATE</button><button onclick="loadRobot('servo')">SERVO SWEEP TEMPLATE</button><button onclick="loadRobot('ultrasonic')">ULTRASONIC SENSOR TEMPLATE</button></div></section><section class="panel editor-panel"><div class="panel-head">ROBOT FIRMWARE EDITOR <i>LOCAL DRAFT</i></div><textarea id="robotCode" spellcheck="false">void setup() {\\n  pinMode(LED_BUILTIN, OUTPUT);\\n}\\n\\nvoid loop() {\\n  digitalWrite(LED_BUILTIN, HIGH);\\n  delay(500);\\n  digitalWrite(LED_BUILTIN, LOW);\\n  delay(500);\\n}</textarea><div class="toolbar"><button class="primary" onclick="inspectCode()">CHECK CODE STRUCTURE</button><button onclick="downloadCode()">EXPORT .INO</button></div><pre class="output" id="robotOutput">Select a template or edit your firmware.</pre></section></div>""",
    "virus":"""<div class="notice warning">Research-only workspace. No virus creation, payloads, persistence, spreading, evasion, credential theft, or destructive actions.</div><div class="action-grid"><button onclick="apiAction('hash_help')">HASH & SAMPLE IDENTIFICATION</button><button onclick="apiAction('ioc_help')">INDICATOR OF COMPROMISE GUIDE</button><button onclick="apiAction('containment')">INCIDENT CONTAINMENT PLAYBOOK</button></div><pre class="output" id="actionOutput">Defensive malware research console ready.</pre><section class="panel terminal-panel"><div class="panel-head">RESEARCH TERMINAL</div><div class="terminal" id="terminal"><div>[RESEARCH] Safe analysis environment initialized.</div></div><form class="command" onsubmit="runCommand(event,'virus')"><b>fyro@research:~$</b><input id="cmd-virus" placeholder="help"><button>EXECUTE</button></form></section>"""
    }
    c=db()
    ctx={"cases":c.execute("SELECT COUNT(*) n FROM cases").fetchone()["n"],"events":c.execute("SELECT COUNT(*) n FROM events").fetchone()["n"],"platform":platform.system()+" "+platform.release(),"event_rows":c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 60").fetchall(),"case_rows":c.execute("SELECT * FROM cases ORDER BY id DESC LIMIT 50").fetchall()}
    c.close()
    body=render_template_string(bodies[name],**ctx)
    return page(title,{"dashboard":"Secure operations overview and local telemetry.","network":"Map responding devices on your authorized local network.","robotics":"Design and validate firmware drafts for supported robotics boards.","virus":"Defensive malware research, indicators and incident response."}.get(name,"Specialized defensive workspace."),body,name)

@app.route("/case",methods=["POST"])
def create_case():
    title=request.form.get("title","").strip()[:120]; notes=request.form.get("notes","").strip()[:4000]
    if title:
        c=db(); c.execute("INSERT INTO cases(title,notes,created) VALUES(?,?,?)",(title,notes,time.strftime("%Y-%m-%d %H:%M"))); c.commit(); c.close(); log("Cases","Created case: "+title)
    return redirect(url_for("section",name="cases"))

@app.route("/api/command",methods=["POST"])
def command():
    data=request.get_json(silent=True) or {}; section=data.get("section","dashboard"); cmd=data.get("command","").strip().lower()
    allowed={"help":"Available: help, status, modules, scope, clear","status":"FYRO_X3 local defensive session is active.","modules":"12 modules loaded: dashboard, network, defense, android, website, scam, monitor, cases, recovery, malware, robotics, virus.","scope":"Authorized local systems only. No public-range or third-party scanning.","clear":"Terminal display can be cleared from the interface."}
    out=allowed.get(cmd,"Command not recognized. Type help. This terminal accepts FYRO safe commands only; it is not an operating-system shell.")
    log(section,"Terminal command: "+cmd[:80])
    return jsonify(output=out,stamp=time.strftime("%H:%M:%S"))

def local_ip():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1",80)); return s.getsockname()[0]
    except Exception: return "127.0.0.1"
    finally: s.close()

@app.route("/api/scan",methods=["POST"])
def scan():
    ip=local_ip()
    if ip=="127.0.0.1": return jsonify(error="No active local network interface detected."),400
    net=ipaddress.ip_network(ip+"/24",strict=False)
    if not net.is_private: return jsonify(error="Scan blocked: detected network is not private."),403
    def probe(addr):
        cmd=["ping","-n","1","-w","350",str(addr)] if os.name=="nt" else ["ping","-c","1","-W","1",str(addr)]
        try: return str(addr) if subprocess.run(cmd,capture_output=True,timeout=2).returncode==0 else None
        except Exception: return None
    found=[ip]
    with ThreadPoolExecutor(max_workers=24) as pool:
        fs=[pool.submit(probe,a) for a in net.hosts() if str(a)!=ip]
        for f in as_completed(fs):
            x=f.result()
            if x: found.append(x)
    macs={}
    try:
        out=subprocess.run(["arp","-a"],capture_output=True,text=True,timeout=4).stdout
        for line in out.splitlines():
            m=re.search(r"(\\d+\\.\\d+\\.\\d+\\.\\d+)\\s+([0-9a-fA-F:-]{17})",line)
            if m: macs[m.group(1)]=m.group(2)
    except Exception: pass
    rows=[]
    for addr in sorted(set(found),key=lambda x:tuple(map(int,x.split(".")))):
        try: host=socket.gethostbyaddr(addr)[0]
        except Exception: host="Unknown device"
        rows.append({"ip":addr,"host":host,"mac":macs.get(addr,"Not in ARP cache"),"status":"RESPONDING"})
    log("Network",f"Local /24 scan completed: {len(rows)} responding nodes")
    return jsonify(devices=rows,scope=str(net))

@app.route("/api/action",methods=["POST"])
def action():
    d=request.get_json(silent=True) or {}; a=d.get("action",""); out=""
    try:
        if a=="defender":
            if os.name!="nt": out="This read-only check is available on Windows only."
            else:
                r=subprocess.run(["powershell","-NoProfile","-Command","Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | Format-List"],capture_output=True,text=True,timeout=12)
                out=r.stdout or r.stderr or "No status returned."
        elif a=="firewall":
            if os.name!="nt": out="This read-only check is available on Windows only."
            else:
                r=subprocess.run(["netsh","advfirewall","show","allprofiles","state"],capture_output=True,text=True,timeout=8); out=r.stdout or r.stderr
        elif a=="security":
            if os.name=="nt": os.startfile("windowsdefender:"); out="Windows Security launch requested."
            else: out="Open your operating system's built-in security center."
        elif a=="adb":
            r=subprocess.run(["adb","devices"],capture_output=True,text=True,timeout=8); out=r.stdout or r.stderr or "No ADB output."
        elif a=="android_guide": out="1. Confirm ownership. 2. Back up accessible data. 3. Verify the linked account. 4. Follow the manufacturer's official recovery guide. No lock bypass."
        elif a=="website":
            from urllib.parse import urlparse
            raw=d.get("url","").strip(); u=urlparse(raw if "://" in raw else "https://"+raw)
            if not u.hostname: out="Enter a valid hostname."
            else:
                import urllib.request, ssl
                req=urllib.request.Request("https://"+u.hostname,headers={"User-Agent":"FYRO-X3-ReadOnly/1.0"})
                with urllib.request.urlopen(req,timeout=8,context=ssl.create_default_context()) as res:
                    out="HOST: "+u.hostname+"\\nHTTP: "+str(res.status)+"\\n"+ "\\n".join(h+": "+str(res.headers.get(h,"NOT PRESENT")) for h in ["Strict-Transport-Security","Content-Security-Policy","X-Content-Type-Options","X-Frame-Options","Referrer-Policy"])
        elif a=="scam":
            from urllib.parse import urlparse
            raw=d.get("url","").strip(); u=urlparse(raw if "://" in raw else "https://"+raw); host=u.hostname or ""
            flags=[]
            if not host or "." not in host: flags.append("Malformed hostname")
            if "@" in raw: flags.append("Contains @ character")
            if host.startswith("xn--") or ".xn--" in host: flags.append("Punycode hostname")
            if len(host)>50: flags.append("Unusually long hostname")
            out="HOST: "+(host or "not detected")+"\\nFLAGS: "+("; ".join(flags) if flags else "No simple format flags") +"\\nVERDICT: UNKNOWN. This is not a reputation check."
        elif a=="hash_help": out="Use Malware Analysis Lab to calculate SHA-256 and inspect printable strings. Compare hashes with trusted vendor advisories; a hash alone is not a verdict."
        elif a=="ioc_help": out="Record file hashes, suspicious domains, timestamps and affected asset IDs. Preserve evidence and validate indicators with trusted threat-intelligence sources."
        elif a=="containment": out="1. Isolate the affected device from networks if safe. 2. Preserve logs and evidence. 3. Notify the responsible administrator. 4. Scan with trusted security tools. 5. Restore from known-good backups."
        else: out="Unknown diagnostic."
    except Exception as e: out="Diagnostic unavailable: "+str(e)
    log("Diagnostics",a+" check requested")
    return jsonify(output=out)

@app.route("/api/analyze",methods=["POST"])
def analyze():
    f=request.files.get("sample")
    if not f: return jsonify(error="Choose a file first."),400
    blob=f.read(12*1024*1024+1)
    if len(blob)>12*1024*1024: return jsonify(error="File exceeds 12 MB limit."),413
    strings=re.findall(rb"[ -~]{7,}",blob[:1024*1024])
    out="FILE: "+(Path(f.filename or "sample").name)+"\\nSIZE: "+str(len(blob))+" bytes\\nSHA-256: "+hashlib.sha256(blob).hexdigest()+"\\nPRINTABLE STRINGS (first 25):\\n"
    out+="\\n".join(x.decode("ascii","replace")[:180] for x in strings[:25]) or "(none found)"
    out+="\\n\\nStatic indicators only. This does not prove the file is safe or malicious."
    log("Malware Lab","Static analysis completed for uploaded sample (not retained)")
    return jsonify(output=out)

TEMPLATE = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}} | FYRO_X3 SECRET LAB</title><style>
:root{--bg:#050907;--panel:#0a1410;--panel2:#0d1b14;--line:#1c5936;--green:#57ff91;--mint:#b8ffd0;--muted:#789b85;--red:#ff657a;--gold:#f4ce72}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 70% 0%,#10271a 0,transparent 40%),linear-gradient(135deg,#040705,#07110b 60%,#030605);color:#eaffef;font:14px Inter,Segoe UI,Arial;min-height:100vh}body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.16;background-image:linear-gradient(rgba(67,255,133,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(67,255,133,.07) 1px,transparent 1px);background-size:42px 42px;mask-image:linear-gradient(to bottom,black,transparent)}.shell{display:grid;grid-template-columns:265px 1fr;min-height:100vh;position:relative}.sidebar{background:rgba(4,11,7,.94);border-right:1px solid #17452c;padding:22px 14px;display:flex;flex-direction:column;z-index:2}.brand{padding:10px 12px 25px;border-bottom:1px solid #163c27}.brandmark{font:800 27px Consolas;color:#f3fff6;letter-spacing:2px;text-shadow:0 0 22px #36ff7c}.brand small{display:block;color:var(--green);letter-spacing:4px;margin-top:6px;font:11px Consolas}.brand p{color:#6e9c7d;font:9px Consolas;letter-spacing:2px}.navlabel{color:#547b61;font:10px Consolas;letter-spacing:2px;padding:24px 12px 9px}.nav a{display:flex;align-items:center;gap:12px;color:#9bbca5;text-decoration:none;padding:12px;border:1px solid transparent;border-radius:7px;margin:3px 0;font-size:12px;transition:.2s}.nav a:hover,.nav a.active{background:linear-gradient(90deg,#123d25,#0b1d13);border-color:#236c40;color:#caffd9;box-shadow:inset 3px 0 var(--green),0 0 20px #1aff6410}.ico{width:22px;text-align:center;color:var(--green);font:18px Consolas}.sidefoot{margin-top:auto;padding:16px 10px;color:#557c62;font:10px Consolas;border-top:1px solid #173c27}.sidefoot a{color:var(--green);text-decoration:none}.main{padding:30px 36px;min-width:0}.topbar{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #183e29;padding-bottom:18px;margin-bottom:28px}.crumb{font:11px Consolas;color:#6f9e7e;letter-spacing:2px}.secure{color:var(--green);font:10px Consolas;letter-spacing:1px}.secure:before{content:"";display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;box-shadow:0 0 12px var(--green);margin-right:9px}.heading h1{font:700 clamp(25px,3vw,38px) Consolas;margin:0;color:#dffff0;letter-spacing:1px;text-shadow:0 0 24px #37ff6a22}.heading p{color:var(--muted);margin:10px 0 25px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}.stat,.panel{background:linear-gradient(145deg,#0c1911dd,#07100bdd);border:1px solid #1b5132;box-shadow:0 12px 38px #0006,inset 0 1px #ffffff08;border-radius:9px}.stat{padding:18px;position:relative;overflow:hidden}.stat:after{content:"";position:absolute;width:90px;height:90px;border:1px solid #2b9850;border-radius:50%;right:-38px;top:-42px;opacity:.25}.stat span,.stat small{display:block;color:#729b7e;font:10px Consolas;letter-spacing:1px}.stat b{display:block;color:var(--green);font:700 26px Consolas;margin:12px 0 7px}.grid2{display:grid;grid-template-columns:1.15fr .85fr;gap:16px;margin-bottom:17px}.panel{padding:18px;margin-bottom:17px;min-width:0}.panel-head{display:flex;justify-content:space-between;gap:10px;color:#b9f6ca;font:11px Consolas;letter-spacing:1.5px;padding-bottom:14px;border-bottom:1px solid #1a422b;margin-bottom:15px}.panel-head i{font-style:normal;color:#598569;font-size:9px}.radar-panel canvas{width:100%;height:300px;display:block}.radar-foot{display:flex;align-items:center;gap:9px;color:#79a889;font:10px Consolas}.pulse{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 10px var(--green)}button{cursor:pointer;border:1px solid #286a40;background:#10271a;color:#caffd8;padding:10px 14px;border-radius:5px;font:10px Consolas;letter-spacing:.7px;transition:.2s}button:hover{background:#17452b;border-color:var(--green);box-shadow:0 0 18px #35ff6a20}.primary{background:linear-gradient(110deg,#14552d,#0e321d);border-color:#3a9b58;color:#eaffef}.mini{margin-left:auto;padding:7px 10px}.telemetry>div{display:flex;justify-content:space-between;padding:13px 2px;border-bottom:1px solid #173724}.telemetry span{color:#668b73;font:10px Consolas}.telemetry b{color:#c6f5d1;font:10px Consolas}.notice{border:1px solid #735e27;background:#211d0d;color:#d9c98f;padding:14px 16px;border-radius:6px;margin:0 0 17px;line-height:1.6;font-size:12px}.notice.warning{border-color:#743d36;background:#21110f;color:#e9a79e}.terminal{background:#020604;border:1px solid #183d28;border-radius:5px;padding:14px;height:140px;overflow:auto;color:#8df6a8;font:11px/1.8 Consolas}.terminal div:before{content:"› ";color:#3eaa61}.command{display:flex;align-items:center;gap:10px;background:#08130c;padding:10px;border:1px solid #1a492d;border-top:0}.command b{color:var(--green);font:11px Consolas;white-space:nowrap}.command input,.input-row input,.case-form input,.case-form textarea,select{background:#030906;border:1px solid #245237;color:#d7ffe1;padding:12px;border-radius:4px;outline:none;min-width:0}.command input{flex:1}.command input:focus,.input-row input:focus{border-color:var(--green)}.toolbar,.input-row{display:flex;gap:12px;align-items:center;margin:15px 0 20px}.toolbar span{color:#77a486;font:10px Consolas}.input-row input{flex:1;width:100%}.output{white-space:pre-wrap;overflow:auto;background:#020604;border:1px solid #183d28;padding:16px;color:#9ff3b3;border-radius:5px;min-height:140px;font:11px/1.7 Consolas}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font:11px Consolas}th{text-align:left;color:#75a985;padding:12px;border-bottom:1px solid #255638}td{padding:13px 12px;border-bottom:1px solid #132e1e;color:#c9efd3}.action-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0}.action-grid.vertical{grid-template-columns:1fr}.action-grid button{min-height:55px}.event{display:grid;grid-template-columns:160px 150px 1fr;gap:12px;padding:14px 5px;border-bottom:1px solid #173724;color:#bde8c8}.event time{color:#638d70;font:10px Consolas}.event b{color:var(--green);font:10px Consolas}.event span{font-size:12px}.empty{padding:25px;color:#73957e}.case-form{display:grid;gap:10px;margin-bottom:20px}.case-form textarea{min-height:85px;resize:vertical}.checklist{color:#bce6c7;line-height:2.4}.robot-layout{display:grid;grid-template-columns:230px 1fr;gap:15px}.editor-panel textarea{width:100%;height:390px;resize:vertical;background:#020604;color:#9dffb5;border:1px solid #1a492d;padding:15px;font:12px/1.6 Consolas;outline:none}.editor-panel .toolbar{margin-bottom:0}.auth-wrap{min-height:100vh;display:grid;place-items:center;padding:20px}.auth-card{width:min(440px,100%);background:#09150e;border:1px solid #23623b;padding:36px;border-radius:12px;box-shadow:0 0 90px #1bff5b12}.sigil{text-align:center;color:var(--green);font-size:42px;text-shadow:0 0 25px #39ff68}.auth-card h1{text-align:center;font:22px Consolas;color:#dfffea}.auth-card p,.auth-card small{display:block;text-align:center;color:#769a82;line-height:1.6}.auth-card label{display:block;color:#83b592;font:10px Consolas;margin:18px 0 8px}.auth-card input{width:100%;background:#020805;border:1px solid #28563a;padding:13px;color:white}.wide{width:100%;margin:22px 0 10px}.error{color:#ff929d;text-align:center}.auth-card .eyebrow{text-align:center;color:var(--green);font:10px Consolas;letter-spacing:3px;margin-top:8px}@media(max-width:1000px){.shell{grid-template-columns:215px 1fr}.main{padding:22px}.stats{grid-template-columns:repeat(2,1fr)}.grid2{grid-template-columns:1fr}}@media(max-width:700px){.shell{display:block}.sidebar{padding:12px}.brand{padding:5px 10px 12px}.nav{display:flex;overflow:auto;gap:5px}.navlabel,.sidefoot{display:none}.nav a{white-space:nowrap;padding:9px}.main{padding:18px 13px}.stats{grid-template-columns:repeat(2,1fr)}.robot-layout{grid-template-columns:1fr}.action-grid{grid-template-columns:1fr}.event{grid-template-columns:1fr;gap:5px}.topbar{margin-bottom:20px}}
</style></head><body>{% if setup or not session_owner %}<div class="auth-wrap"><div class="auth-card"><div class="sigil">⛨</div><div class="eyebrow">FYRO_X3 // PRIVATE ACCESS</div><h1>{{'INITIALIZE YOUR LAB' if setup else 'AUTHENTICATION REQUIRED'}}</h1><p>{{'Create the owner password. It is stored as a secure hash on this computer.' if setup else 'Local owner access only.'}}</p>{% if error %}<div class="error">{{error}}</div>{% endif %}<form method="post" action="/login"><label>OWNER PASSWORD</label><input name="password" type="password" minlength="12" required><label>{% if setup %}CONFIRM PASSWORD{% endif %}</label>{% if setup %}<input name="confirm" type="password" minlength="12" required>{% endif %}<button class="primary wide">{{'CREATE PRIVATE ACCESS' if setup else 'UNLOCK FYRO_X3'}}</button></form><small>Runs locally on this PC. Do not expose the server to the public internet.</small></div></div>{% else %}<div class="shell"><aside class="sidebar"><div class="brand"><div class="brandmark">⛨ FYRO_X3</div><small>SECRET LAB</small><p>SECURE // ANALYZE // PROTECT</p></div><div class="navlabel">OPERATIONS MODULES</div><nav class="nav">{% for s in sections %}<a href="/lab/{{s[0]}}" class="{{'active' if active==s[0] else ''}}"><span class="ico">{{s[3]}}</span>{{s[1]}}</a>{% endfor %}</nav><div class="sidefoot">LOCAL DEFENSIVE WORKSTATION<br><br><a href="/logout">[ LOCK SESSION ]</a></div></aside><main class="main"><div class="topbar"><div class="crumb">FYRO_X3 / SECRET OPERATIONS / {{title|upper}}</div><div class="secure">PRIVATE SESSION ACTIVE</div></div><div class="heading"><h1>{{title|upper}}</h1><p>{{subtitle}}</p></div>{{body|safe}}</main></div>{% endif %}<script>
function termLine(id,text){let el=document.getElementById(id);if(!el)return;let d=document.createElement('div');d.textContent=text;el.appendChild(d);el.scrollTop=el.scrollHeight}
async function runCommand(e,section){e.preventDefault();let inp=document.getElementById('cmd-'+section),cmd=inp.value.trim();if(!cmd)return;termLine('terminal', 'fyro@'+section+':~$ '+cmd);inp.value='';let r=await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({section,command:cmd})});let j=await r.json();termLine('terminal','['+j.stamp+'] '+j.output)}
async function apiAction(action){let extra={};if(action==='website')extra.url=document.getElementById('websiteUrl').value;if(action==='scam')extra.url=document.getElementById('scamUrl').value;let el=document.getElementById('actionOutput');if(el)el.textContent='Running read-only diagnostic...';let r=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...extra})});let j=await r.json();if(el)el.textContent=j.output}
async function scanNetwork(){let s=document.getElementById('scanStatus');if(s)s.textContent='SCANNING PRIVATE LAN...';termLine('terminal','Starting bounded private /24 discovery...');let r=await fetch('/api/scan',{method:'POST'});let j=await r.json();if(!r.ok){if(s)s.textContent=j.error;termLine('terminal',j.error);return}let body=document.getElementById('devices');if(body)body.innerHTML='';j.devices.forEach(d=>{let tr=document.createElement('tr');[d.ip,d.host,d.mac,d.status].forEach(v=>{let td=document.createElement('td');td.textContent=v;tr.appendChild(td)});body&&body.appendChild(tr)});let c=document.getElementById('scanCount');if(c)c.textContent=j.devices.length+' NODES';let n=document.getElementById('nodeCount');if(n)n.textContent=j.devices.length;if(s)s.textContent='SCAN COMPLETE · '+j.scope;termLine('terminal','Completed: '+j.devices.length+' responding devices.')}
const cv=document.getElementById('radar');if(cv){let ctx=cv.getContext('2d'),a=0;function draw(){let w=cv.width,h=cv.height,cx=w/2,cy=h/2,r=Math.min(w,h)*.43;ctx.clearRect(0,0,w,h);ctx.strokeStyle='#1b5733';ctx.lineWidth=1;for(let k=1;k<=4;k++){ctx.beginPath();ctx.arc(cx,cy,r*k/4,0,Math.PI*2);ctx.stroke()}ctx.beginPath();ctx.moveTo(cx-r,cy);ctx.lineTo(cx+r,cy);ctx.moveTo(cx,cy-r);ctx.lineTo(cx,cy+r);ctx.stroke();let g=ctx.createRadialGradient(cx,cy,0,cx,cy,r);g.addColorStop(0,'#44ff7b55');g.addColorStop(1,'#44ff7b00');ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(cx,cy);ctx.arc(cx,cy,r,a,a+.7);ctx.closePath();ctx.fill();ctx.strokeStyle='#57ff91';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(cx,cy);ctx.lineTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r);ctx.stroke();ctx.fillStyle='#c7ffd5';ctx.font='11px Consolas';ctx.fillText('LOCAL SCOPE',12,20);a=(a+.018)%(Math.PI*2);requestAnimationFrame(draw)}draw()}
function loadRobot(type){let board=document.getElementById('board').value;let code='';if(type==='blink')code='void setup() {\\n  pinMode(LED_BUILTIN, OUTPUT);\\n}\\nvoid loop() {\\n  digitalWrite(LED_BUILTIN, HIGH);\\n  delay(500);\\n  digitalWrite(LED_BUILTIN, LOW);\\n  delay(500);\\n}';if(type==='servo')code='#include <Servo.h>\\nServo arm;\\nvoid setup() { arm.attach(9); }\\nvoid loop() {\\n  for (int p=0; p<=180; p+=2) { arm.write(p); delay(15); }\\n  for (int p=180; p>=0; p-=2) { arm.write(p); delay(15); }\\n}';if(type==='ultrasonic')code='const int trigPin = 9;\\nconst int echoPin = 10;\\nvoid setup() {\\n  pinMode(trigPin, OUTPUT); pinMode(echoPin, INPUT);\\n  Serial.begin(9600);\\n}\\nvoid loop() {\\n  digitalWrite(trigPin, LOW); delayMicroseconds(2);\\n  digitalWrite(trigPin, HIGH); delayMicroseconds(10);\\n  digitalWrite(trigPin, LOW);\\n  long duration = pulseIn(echoPin, HIGH, 30000);\\n  float cm = duration * 0.0343 / 2.0;\\n  Serial.println(cm); delay(250);\\n}';document.getElementById('robotCode').value=code;document.getElementById('robotOutput').textContent='Loaded '+type+' template for '+board+'. Check pin compatibility before wiring.'}
function inspectCode(){let c=document.getElementById('robotCode').value,o=[];o.push('Lines: '+c.split('\\n').length);o.push('Braces balanced: '+((c.match(/{/g)||[]).length===(c.match(/}/g)||[]).length?'YES':'NO'));o.push('setup() found: '+/setup\\s*\\(/.test(c));o.push('loop() found: '+/loop\\s*\\(/.test(c));o.push('This is a lightweight structure check, not a compiler.');document.getElementById('robotOutput').textContent=o.join('\\n')}
function downloadCode(){let blob=new Blob([document.getElementById('robotCode').value],{type:'text/plain'}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='fyro_robot_firmware.ino';a.click();URL.revokeObjectURL(a.href)}
let ff=document.getElementById('fileForm');if(ff)ff.addEventListener('submit',async e=>{e.preventDefault();let out=document.getElementById('actionOutput');out.textContent='Analyzing sample in memory...';let r=await fetch('/api/analyze',{method:'POST',body:new FormData(ff)});let j=await r.json();out.textContent=j.output||j.error});
</script></body></html>
"""

@app.route("/health")
def health(): return jsonify(status="ok",app="FYRO_X3",version="4.0-web-local")

if __name__=="__main__":
    print("\\nFYRO_X3 SECRET LAB | Local Web Edition")
    print("Open: http://127.0.0.1:5000")
    print("First launch: create a strong owner password.")
    app.run(host="127.0.0.1",port=5000,debug=False)
