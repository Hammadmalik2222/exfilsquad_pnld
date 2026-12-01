import secrets
import hashlib
import hmac
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="PNLD — Police National Legal Database Portal")

# =====================================================================
# OFFICER DATABASE (8 Officers across UK Police Forces)
# =====================================================================
OFFICERS = {
    "pc_smith": {
        "badge": "PNLD-0412",
        "name": "PC Oliver Smith",
        "rank": "Police Constable",
        "force": "West Yorkshire Police",
        "dept": "Response & Patrol",
        "email": "o.smith@westyorkshire.pnn.police.uk",
        "pw": "b2a",
    },
    "pc_jones": {
        "badge": "PNLD-0489",
        "name": "PC Amelia Jones",
        "rank": "Police Constable",
        "force": "Greater Manchester Police",
        "dept": "Custody Suite",
        "email": "a.jones@gmp.pnn.police.uk",
        "pw": "sunshine",
    },
    "it_support": {
        "badge": "PNLD-0019",
        "name": "R. Patel",
        "rank": "Senior IT Administrator",
        "force": "PNLD National Operations",
        "dept": "System Administration",
        "email": "it.support@pnld.pnn.police.uk",
        "pw": "admin123",
    },
    "sgt_taylor": {
        "badge": "PNLD-0231",
        "name": "Sgt Harry Taylor",
        "rank": "Custody Sergeant",
        "force": "Metropolitan Police",
        "dept": "Case File Review",
        "email": "h.taylor@met.pnn.police.uk",
        "pw": "P@ssw0rd",
    },
    "insp_wilson": {
        "badge": "PNLD-0108",
        "name": "Insp. George Wilson",
        "rank": "Inspector",
        "force": "West Midlands Police",
        "dept": "Warrants & Legal Guidance",
        "email": "g.wilson@west-midlands.pnn.police.uk",
        "pw": "police2024",
    },
    "det_brown": {
        "badge": "PNLD-0174",
        "name": "DC Sophia Brown",
        "rank": "Detective Constable",
        "force": "Regional Cyber Crime Unit",
        "dept": "Digital Forensics",
        "email": "s.brown@rccu.pnn.police.uk",
        "pw": "p0l1c3",
    },
    "supt_clark": {
        "badge": "PNLD-0042",
        "name": "Supt. Edward Clark",
        "rank": "Superintendent",
        "force": "Counter-Terrorism Policing",
        "dept": "National Intelligence Liaison",
        "email": "e.clark@ctp.pnn.police.uk",
        "pw": "K9#vL2!xQ8@mR5$z",
    },
    "chief_davies": {
        "badge": "PNLD-0003",
        "name": "Chief Const. E. Davies",
        "rank": "Chief Constable",
        "force": "NPCC Executive Board",
        "dept": "National Command",
        "email": "e.davies@npcc.pnn.police.uk",
        "pw": "crimson-falcon-glacier-anchor",
    },
}

# =====================================================================
# [LOOPHOLE #2 IN CODE]: Fast Unsalted MD5 Password Hashing
# Passwords are hashed with raw MD5 without any salt or key stretching
# =====================================================================


def hash_password(password: str) -> str:
    return hashlib.md5(password.encode("utf-8")).hexdigest()


CREDENTIAL_STORE = {
    username: hash_password(info["pw"])
    for username, info in OFFICERS.items()
}


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=64)


def render_layout(title: str, active_tab: str, body_html: str) -> str:
    def nav_cls(tab: str) -> str:
        return "nav-link active" if tab == active_tab else "nav-link"

    return f"""<!DOCTYPE html>
<html>
<head>
    <title>PNLD — {title}</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; font-family: 'Segoe UI', Arial, sans-serif; background: #f1f5f9; color: #1e293b; }}
        .header {{
            background: #0f294a; color: white; padding: 16px 40px;
            display: flex; justify-content: space-between; align-items: center;
            border-bottom: 4px solid #c59b27;
        }}
        .brand {{ display: flex; align-items: center; gap: 14px; }}
        .badge-logo {{
            background: #1e3a8a; border: 2px solid #c59b27; color: #fff;
            font-weight: 800; padding: 8px 12px; border-radius: 4px; font-size: 14px;
        }}
        .brand h1 {{ margin: 0; font-size: 20px; letter-spacing: 0.3px; }}
        .brand p {{ margin: 2px 0 0 0; font-size: 12px; color: #cbd5e1; }}
        .nav {{ display: flex; gap: 18px; }}
        .nav-link {{
            color: #e2e8f0; text-decoration: none; font-size: 13.5px;
            font-weight: 600; padding: 8px 14px; border-radius: 4px;
        }}
        .nav-link:hover, .nav-link.active {{ background: #1e3a8a; color: #ffffff; }}
        .wrap {{ max-width: 1180px; margin: 28px auto; padding: 0 24px; }}
        .card {{
            background: white; border: 1px solid #cbd5e1; border-radius: 6px;
            padding: 22px 26px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); margin-bottom: 20px;
        }}
        .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-top: 18px; }}
        .stat-box {{
            background: #f8fafc; border-left: 4px solid #0f294a; padding: 14px 18px;
            border-radius: 4px; border-top: 1px solid #e2e8f0; border-right: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;
        }}
        .stat-box h4 {{ margin: 0; font-size: 12px; color: #64748b; text-transform: uppercase; }}
        .stat-box .num {{ font-size: 22px; font-weight: 700; color: #0f294a; margin-top: 6px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13.5px; }}
        th, td {{ border: 1px solid #e2e8f0; padding: 10px 12px; text-align: left; }}
        th {{ background: #0f294a; color: white; font-size: 12px; text-transform: uppercase; }}
        tr:nth-child(even) {{ background: #f8fafc; }}
        input {{
            width: 100%; padding: 10px 12px; border: 1px solid #94a3b8;
            border-radius: 4px; font-size: 14px; margin-top: 5px; margin-bottom: 14px;
        }}
        .btn {{
            background: #0f294a; color: white; border: none; padding: 11px 20px;
            border-radius: 4px; font-weight: 600; cursor: pointer; font-size: 14px;
        }}
        .btn:hover {{ background: #1e3a8a; }}
        .footer {{
            text-align: center; color: #64748b; font-size: 12px; padding: 24px;
            border-top: 1px solid #cbd5e1; margin-top: 40px;
        }}
        .tag {{
            background: #e2e8f0; color: #0f294a; padding: 3px 8px;
            border-radius: 4px; font-family: Consolas, monospace; font-size: 12px; font-weight: 600;
        }}
    </style>
</head>
<body>
    <div class="header">
        <div class="brand">
            <div class="badge-logo">PNLD // UK</div>
            <div>
                <h1>Police National Legal Database (PNLD)</h1>
                <p>National Legal Reference & Criminal Justice Portal for 43 UK Police Forces</p>
            </div>
        </div>
        <div class="nav">
            <a class="{nav_cls('home')}" href="/">1. Home & Legal Search</a>
            <a class="{nav_cls('directory')}" href="/staff-directory">2. Force Liaison Directory</a>
            <a class="{nav_cls('login')}" href="/officer-login">3. Officer Sign-In</a>
            <a class="{nav_cls('portal')}" href="/case-portal">4. Restricted Case Portal</a>
        </div>
    </div>
    <div class="wrap">
        {body_html}
    </div>
    <div class="footer">
        Police National Legal Database (PNLD) — West Yorkshire Police OPCC | Official Criminal Justice Intranet Service
    </div>
</body>
</html>"""

# PAGE 1: Home Page


@app.get("/", response_class=HTMLResponse)
def home_page():
    body = """
    <div class="card">
        <h2 style="margin-top:0; color:#0f294a;">Welcome to the Police National Legal Database (PNLD)</h2>
        <p>The PNLD is the official national information service providing criminal law guidance, offence wording,
           charge codes, and operational case files to all 43 territorial police forces across England and Wales.</p>
        <div class="grid-3">
            <div class="stat-box"><h4>Subscribed Forces</h4><div class="num">43 UK Police Forces</div></div>
            <div class="stat-box"><h4>Criminal Offence Codes</h4><div class="num">14,820+ Statutes</div></div>
            <div class="stat-box"><h4>Registered Officers & Staff</h4><div class="num">135,000+ Users</div></div>
        </div>
    </div>
    <div class="card">
        <h3 style="margin-top:0; color:#0f294a;">Quick Statute & CJS Offence Code Lookup</h3>
        <table>
            <tr><th>CJS Code</th><th>Legislation / Act</th><th>Offence Title</th><th>Classification</th></tr>
            <tr><td><span class="tag">CA17001</span></td><td>Criminal Justice (Offences Relating to Information Systems) Act</td><td>Unauthorised access to information system</td><td>Indictable</td></tr>
            <tr><td><span class="tag">CM90001</span></td><td>Computer Misuse Act 1990 (s.1)</td><td>Unauthorised access to computer material</td><td>Either Way</td></tr>
            <tr><td><span class="tag">DP18004</span></td><td>Data Protection Act 2018 (s.170)</td><td>Unlawful obtaining or disclosure of personal data</td><td>Either Way</td></tr>
        </table>
    </div>
    """
    return render_layout("Home & Legal Search", "home", body)

# PAGE 2: Staff Directory [LOOPHOLE #1: Leaks valid login usernames publicly]


@app.get("/staff-directory", response_class=HTMLResponse)
def staff_directory_page():
    rows = "".join(
        f"<tr><td><b>{info['badge']}</b></td><td>{info['name']}</td><td>{info['rank']}</td>"
        f"<td>{info['force']} — {info['dept']}</td><td><span class='tag'>{username}</span></td><td>{info['email']}</td></tr>"
        for username, info in OFFICERS.items()
    )
    body = f"""
    <div class="card">
        <h2 style="margin-top:0; color:#0f294a;">Regional Force Liaison & Support Directory</h2>
        <p style="color:#475569; font-size:14px;">
            Contact details for regional PNLD force champions, warrant officers, and system administrators.
            For portal assistance, quote the officer's <b>System Username</b> or Badge ID.
        </p>
        <table>
            <thead>
                <tr><th>Badge ID</th><th>Officer Name</th><th>Rank</th><th>Force & Department</th><th>System Username</th><th>Official Email</th></tr>
            </thead>
            <tbody>{rows}</tbody>
        </table>
    </div>
    """
    return render_layout("Force Liaison Directory", "directory", body)

# PAGE 3: Officer Sign-In Page


@app.get("/officer-login", response_class=HTMLResponse)
def officer_login_page():
    body = """
    <div class="card" style="max-width:480px; margin:20px auto;">
        <h2 style="margin-top:0; color:#0f294a;">PNLD Officer Single Sign-On</h2>
        <p style="color:#475569; font-size:13.5px;">
            Sign in with your PNLD System Username and password to access restricted case files and active warrants.
        </p>
        <label><b>System Username</b></label>
        <input id="username" placeholder="e.g. insp_wilson">
        <label><b>Password</b></label>
        <input id="password" type="password" placeholder="Enter your password">
        <button class="btn" style="width:100%;" onclick="doLogin()">Sign In to Case Portal</button>
        <div id="msg" style="margin-top:14px; font-size:13.5px;"></div>
    </div>
    <script>
        async function doLogin() {
            const username = document.getElementById('username').value.trim();
            const password = document.getElementById('password').value;
            const res = await fetch('/login', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({username, password})
            });
            const data = await res.json();
            const msg = document.getElementById('msg');
            if (data.authenticated) {
                window.location.href = '/case-portal?user=' + encodeURIComponent(username);
            } else {
                msg.innerHTML = "<div style='background:#fee2e2; color:#991b1b; padding:10px; border-radius:4px; border:1px solid #f87171;'><b>Authentication Failed:</b> Invalid username or password.</div>";
            }
        }
    </script>
    """
    return render_layout("Officer Sign-In", "login", body)

# PAGE 4: Restricted Case Portal


@app.get("/case-portal", response_class=HTMLResponse)
def case_portal_page(user: str | None = Query(default=None)):
    if not user or user not in OFFICERS:
        body = """
        <div class="card" style="border-left:5px solid #dc2626;">
            <h2 style="margin-top:0; color:#991b1b;">Restricted Access — Authentication Required</h2>
            <p>You must sign in with a valid PNLD Officer account to view classified warrants and operational case records.</p>
            <a href="/officer-login"><button class="btn">Go to Officer Sign-In</button></a>
        </div>
        """
        return render_layout("Restricted Case Portal", "portal", body)

    info = OFFICERS[user]
    body = f"""
    <div class="card" style="border-left:5px solid #16a34a;">
        <h2 style="margin-top:0; color:#0f294a;">RESTRICTED // PNLD Operational Warrant & Intelligence Console</h2>
        <p>Authenticated Officer: <b>{info['name']} ({info['rank']})</b> | Badge: <span class="tag">{info['badge']}</span> |
           Force: <b>{info['force']} ({info['dept']})</b></p>
    </div>
    <div class="card">
        <h3 style="margin-top:0; color:#0f294a;">Classified Operational Case Files & Active Warrants</h3>
        <table>
            <tr><th>Case Ref</th><th>Operation Name</th><th>Force</th><th>Subject / Warrant Type</th><th>Classification</th></tr>
            <tr><td><span class="tag">PNLD-W-8821</span></td><td>Op Nightfall</td><td>West Midlands</td><td>Section 8 PACE Search Warrant — Digital Devices</td><td>OFFICIAL-SENSITIVE</td></tr>
            <tr><td><span class="tag">PNLD-W-8849</span></td><td>Op Ironclad</td><td>Met Police</td><td>Organised Cyber Fraud — Suspect Custody Dossier</td><td>OFFICIAL-SENSITIVE</td></tr>
            <tr><td><span class="tag">PNLD-W-8904</span></td><td>Op Sentinel</td><td>West Yorkshire</td><td>RIPA Part III Covert Communications Authorisation</td><td>RESTRICTED</td></tr>
        </table>
    </div>
    """
    return render_layout("Restricted Case Portal", "portal", body)


# [PATCHED CODE]: Loopholes Fixed!


USER_SALTS = {u: secrets.token_bytes(16) for u in OFFICERS}
FAILED_ATTEMPTS = {u: 0 for u in OFFICERS}
LOCKED_ACCOUNTS = set()


def hash_password_secure(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)


SECURE_CREDENTIAL_STORE = {
    u: hash_password_secure(info["pw"], USER_SALTS[u])
    for u, info in OFFICERS.items()
}


@app.get("/health")
def health():
    return {"status": "ok", "environment": "synthetic-local-lab", "posture": "patched"}


@app.get("/lab/accounts")
def list_accounts():
    return {"accounts": list(OFFICERS.keys())}


@app.post("/login")
def api_login(payload: LoginRequest):
    user = payload.username
    if user in LOCKED_ACCOUNTS:
        return {"authenticated": False, "locked": True, "reason": "account_locked"}

    if user not in SECURE_CREDENTIAL_STORE:
        return {"authenticated": False, "locked": False}

    candidate = hash_password_secure(payload.password, USER_SALTS[user])
    ok = hmac.compare_digest(SECURE_CREDENTIAL_STORE[user], candidate)

    if not ok:
        FAILED_ATTEMPTS[user] += 1
        if FAILED_ATTEMPTS[user] >= 5:
            LOCKED_ACCOUNTS.add(user)
        return {"authenticated": False, "locked": user in LOCKED_ACCOUNTS}

    # Even if a weak password matches before 5 tries, Patched Mode blocks login without MFA!
    LOCKED_ACCOUNTS.add(user)
    return {"authenticated": False, "locked": True, "reason": "mfa_required_blocked"}
