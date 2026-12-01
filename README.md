# ExfilSquad // PNLD Offensive Credential & Cryptographic Defence Lab (Task 4)

**Module:** Organizational and Societal Cybersecurity (`B9AI106`) — MSc in Cybersecurity, Dublin Business School  
**Lecturer:** Alexander Victor  
**Portfolio Theme:** PNLD Breach Exposes U.K. Police Data on Dark Web  

### 👥 Audit Team (ExfilSquad Security Labs)
- **Hammad Malik** — `20073974`
- **Ahsan Shabbir** — `20102960`
- **Malik Saif Ullah** — `20100856`

---

## 📂 Repository Structure (Two-Stage Demonstration)

This repository is organised into two complete stages to demonstrate both **offensive exploitation of authentication loopholes** and **cryptographic / policy remediation**:

1. **`task4_pnld_lab/` (Stage 1 — Vulnerable PNLD Portal with Loopholes):**
   - 4-page UK Police National Legal Database (PNLD) web portal (`victim_pnld_portal.py`) containing 3 deliberate security loopholes:
     - **LH-01:** Public officer username disclosure on `/staff-directory` and `/lab/accounts`.
     - **LH-02:** Fast unsalted `Raw-MD5` password storage (`hashlib.md5`) and weak user-chosen PINs/words.
     - **LH-03:** Missing rate limiting, account lockout, and MFA on `POST /login`.
   - Includes the **LangGraph Attacker Agent (`attacker_ExfilSquad.py`)**, **ExfilSquad Red-Team C2 Dashboard (`dashboard.py`)**, and four experimental scripts (`trace_graph.py`, `ordering_experiment.py`, `keyspace_lab.py`, `compare_results.py`).

2. **`task4_pnld_lab_patched/` (Stage 2 — Patched & Hardened PNLD Portal):**
   - Remediates the identified loopholes in `victim_pnld_portal.py` using:
     - **Per-user 16-byte cryptographic salts** + **`PBKDF2-HMAC-SHA256` (120,000 iterations)**.
     - **Automatic Account Lockout** after **5 failed login attempts**.
     - **Mandatory MFA enforcement** blocking unauthorized access even if a weak password is guessed.
   - Includes `test_safety.py` (`22 passed` automated safety and scope unit tests).

---

## 🚀 Quick Start

### Run Stage 1 (Vulnerable Lab):
```powershell
cd task4_pnld_lab
python -m uvicorn victim_pnld_portal:app --host 127.0.0.1 --port 8000
# In Terminal 2:
python -m streamlit run dashboard.py
Run Stage 2 (Patched Lab & Safety Tests):
PowerShell

cd task4_pnld_lab_patched
python -m uvicorn victim_pnld_portal:app --host 127.0.0.1 --port 8000
# In Terminal 2:
python -m streamlit run dashboard.py
python -m pytest test_safety.py -q -W ignore