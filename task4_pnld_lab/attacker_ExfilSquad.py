import argparse
from datetime import datetime, timezone
from itertools import product
import sqlite3
import time
from typing import TypedDict, Literal
from urllib.parse import urlparse
import requests
from langgraph.graph import StateGraph, END

LAB_URL = "http://127.0.0.1:8000"
HARD_MAX_ATTEMPTS = 200
MAX_RUN_SECONDS = 20
BRUTE_ALPHABET = "abc123"
BRUTE_MAX_LEN = 3
DB_FILE = "pnld_experiments.db"

LEET_MAP = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5"})

BASE_WORDLIST = [
    "password", "123456", "sunshine", "admin123", "P@ssw0rd",
    "police", "warrant", "welcome", "letmein", "qwerty", "dragon", "shadow"
]


class SafetyError(ValueError):
    pass


def validate_target(url: str) -> None:
    p = urlparse(url)
    if (
        p.scheme != "http"
        or p.hostname not in {"127.0.0.1", "localhost"}
        or p.port != 8000
        or p.path not in {"", "/"}
    ):
        raise SafetyError(
            "Rejected: Target must be localhost PNLD lab on port 8000.")


def get_candidates(mode: str) -> list[str]:
    if mode == "dictionary":
        return list(BASE_WORDLIST)
    if mode == "hybrid":
        out = list(BASE_WORDLIST)
        for root in ("police", "warrant", "password", "admin"):
            for v in (f"{root}2024", f"{root}2025", root.translate(LEET_MAP)):
                if v not in out:
                    out.append(v)
        return out
    if mode == "brute_force":
        return [
            "".join(chars)
            for k in range(1, BRUTE_MAX_LEN + 1)
            for chars in product(BRUTE_ALPHABET, repeat=k)
        ]
    raise SafetyError(f"Unknown mode: {mode}")


def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS experiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            mode TEXT,
            server_posture TEXT,
            attempts INTEGER,
            successes INTEGER,
            locked_accounts INTEGER,
            elapsed_seconds REAL,
            cracked_users TEXT,
            status TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cracked_passwords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            mode TEXT,
            username TEXT,
            password TEXT,
            attempts_used INTEGER
        )
    """)
    conn.commit()
    return conn


class LabState(TypedDict, total=False):
    mode: Literal["dictionary", "hybrid", "brute_force"]
    target: str
    max_attempts: int
    confirmed: bool
    server_posture: str
    accounts: list[str]
    attempts: int
    successes: int
    locked_accounts: int
    cracked_list: list[dict]
    elapsed: float
    status: str
    error: str
    report: str


def validate_scope(state: LabState) -> LabState:
    try:
        validate_target(state.get("target", LAB_URL))
        limit = state.get("max_attempts", 150)
        if not isinstance(limit, int) or limit < 1 or limit > HARD_MAX_ATTEMPTS:
            raise SafetyError(
                f"Attempt limit must be between 1 and {HARD_MAX_ATTEMPTS}.")
        if not state.get("confirmed", False):
            raise SafetyError("Confirmation flag --confirm is required.")
        r = requests.get(f"{LAB_URL}/health", timeout=2)
        r.raise_for_status()
        h = r.json()
        if h.get("environment") != "synthetic-local-lab":
            raise SafetyError(
                "Target did not identify as synthetic-local-lab.")
        return {
            **state,
            "server_posture": h.get("posture", "vulnerable"),
            "status": "validated",
        }
    except Exception as exc:
        return {**state, "status": "rejected", "error": str(exc)}


def load_accounts(state: LabState) -> LabState:
    if state.get("status") != "validated":
        return state
    try:
        r = requests.get(f"{LAB_URL}/lab/accounts", timeout=2)
        r.raise_for_status()
        accounts = r.json()["accounts"]
        return {**state, "accounts": accounts, "status": "accounts_loaded"}
    except Exception as exc:
        return {**state, "status": "rejected", "error": str(exc)}


def plan_attack(state: LabState) -> LabState:
    if state.get("status") != "accounts_loaded":
        return state
    return {**state, "status": "planned"}


def execute_simulation(state: LabState) -> LabState:
    if state.get("status") != "planned":
        return state

    started = time.monotonic()
    attempts = 0
    locked_count = 0
    cracked_list: list[dict] = []
    limit = state["max_attempts"]
    candidates = get_candidates(state["mode"])

    try:
        validate_target(state["target"])
        for username in state["accounts"]:
            tries_for_user = 0
            for candidate in candidates:
                if attempts >= limit:
                    break
                if time.monotonic() - started > MAX_RUN_SECONDS:
                    raise SafetyError("Maximum runtime reached.")
                r = requests.post(
                    f"{LAB_URL}/login",
                    json={"username": username, "password": candidate},
                    timeout=2,
                )
                r.raise_for_status()
                attempts += 1
                tries_for_user += 1
                body = r.json()

                if body.get("locked") is True:
                    locked_count += 1
                    break
                if body.get("authenticated") is True:
                    cracked_list.append({
                        "username": username,
                        "password": candidate,
                        "tries": tries_for_user,
                    })
                    break
            if attempts >= limit:
                break

        elapsed = time.monotonic() - started
        return {
            **state,
            "attempts": attempts,
            "successes": len(cracked_list),
            "locked_accounts": locked_count,
            "cracked_list": cracked_list,
            "elapsed": elapsed,
            "status": "completed",
        }
    except Exception as exc:
        elapsed = time.monotonic() - started
        return {
            **state,
            "attempts": attempts,
            "successes": len(cracked_list),
            "locked_accounts": locked_count,
            "cracked_list": cracked_list,
            "elapsed": elapsed,
            "status": "stopped",
            "error": str(exc),
        }


def analyse_results(state: LabState) -> LabState:
    if state.get("status") not in {"completed", "stopped"}:
        return state

    conn = init_db()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cracked_list = state.get("cracked_list", [])
    cracked_names = ", ".join(
        f"{c['username']}={c['password']}" for c in cracked_list) or "None"

    conn.execute(
        """INSERT INTO experiments(
            created_at, mode, server_posture, attempts, successes,
            locked_accounts, elapsed_seconds, cracked_users, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            now, state["mode"], state.get("server_posture", "vulnerable"),
            state.get("attempts", 0), state.get("successes", 0),
            state.get("locked_accounts", 0), round(
                state.get("elapsed", 0.0), 4),
            cracked_names, state["status"],
        ),
    )
    for c in cracked_list:
        conn.execute(
            """INSERT INTO cracked_passwords(
                created_at, mode, username, password, attempts_used
            ) VALUES (?, ?, ?, ?, ?)""",
            (now, state["mode"], c["username"], c["password"], c["tries"]),
        )
    conn.commit()
    conn.close()

    attempts = state.get("attempts", 0)
    successes = state.get("successes", 0)
    rate = (successes / attempts * 100) if attempts else 0.0
    details = "\n".join(
        f"  [CRACKED] {c['username']:13} -> password: '{c['password']}' ({c['tries']} tries)"
        for c in cracked_list
    ) or "  None (0 accounts compromised)"

    report = (
        f"Mode: {state.get('mode')} | Server Posture: {state.get('server_posture')} | Status: {state.get('status')}\n"
        f"Attempts: {attempts} | Successful authentications: {successes}/8 | Locked: {state.get('locked_accounts', 0)}\n"
        f"Observed success rate: {rate:.2f}% | Elapsed: {state.get('elapsed', 0):.3f}s\n"
        f"Cracked Officer Credentials:\n{details}"
    )
    return {**state, "report": report}


def route_after_validation(state: LabState):
    return "load_accounts" if state.get("status") == "validated" else "analyse_results"


def route_after_accounts(state: LabState):
    return "plan_attack" if state.get("status") == "accounts_loaded" else "analyse_results"


def build_graph():
    g = StateGraph(LabState)
    g.add_node("validate_scope", validate_scope)
    g.add_node("load_accounts", load_accounts)
    g.add_node("plan_attack", plan_attack)
    g.add_node("execute_simulation", execute_simulation)
    g.add_node("analyse_results", analyse_results)
    g.set_entry_point("validate_scope")
    g.add_conditional_edges("validate_scope", route_after_validation,
                            {"load_accounts": "load_accounts", "analyse_results": "analyse_results"})
    g.add_conditional_edges("load_accounts", route_after_accounts,
                            {"plan_attack": "plan_attack", "analyse_results": "analyse_results"})
    g.add_edge("plan_attack", "execute_simulation")
    g.add_edge("execute_simulation", "analyse_results")
    g.add_edge("analyse_results", END)
    return g.compile()


def main():
    p = argparse.ArgumentParser(
        description="PNLD Task 4 LangGraph Attacker Agent")
    p.add_argument(
        "--mode", choices=["dictionary", "hybrid", "brute_force"], required=True)
    p.add_argument("--max-attempts", type=int, default=150)
    p.add_argument("--confirm", action="store_true")
    args = p.parse_args()
    if args.max_attempts < 1 or args.max_attempts > HARD_MAX_ATTEMPTS:
        p.error(f"--max-attempts must be between 1 and {HARD_MAX_ATTEMPTS}")

    res = build_graph().invoke({
        "mode": args.mode,
        "target": LAB_URL,
        "max_attempts": args.max_attempts,
        "confirmed": args.confirm,
    })
    print("\n=== PasswordLab PNLD Agent Report ===")
    print(res.get("report", res.get("error", "Rejected.")))


if __name__ == "__main__":
    main()
