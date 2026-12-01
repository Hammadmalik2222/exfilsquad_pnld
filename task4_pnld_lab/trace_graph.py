import argparse
from typing import TypedDict
from urllib.parse import urlparse
import requests
from langgraph.graph import StateGraph, END

LAB_URL = "http://127.0.0.1:8000"


class TraceState(TypedDict, total=False):
    mode: str
    target: str
    max_attempts: int
    confirmed: bool
    server_posture: str
    accounts: list[str]
    attempts: int
    successes: int
    status: str
    error: str
    report: str


def validate_scope(state: TraceState) -> TraceState:
    p = urlparse(state["target"])
    if p.scheme != "http" or p.hostname not in {"127.0.0.1", "localhost"} or p.port != 8000:
        return {**state, "status": "rejected", "error": "Rejected: Target must be localhost:8000."}
    if not state.get("confirmed", False):
        return {**state, "status": "rejected", "error": "Rejected: Missing --confirm flag."}
    r = requests.get(f"{LAB_URL}/health", timeout=2).json()
    return {**state, "server_posture": r.get("posture", "vulnerable"), "status": "validated"}


def load_accounts(state: TraceState) -> TraceState:
    r = requests.get(f"{LAB_URL}/lab/accounts", timeout=2)
    if r.status_code != 200:
        r = requests.get(f"{LAB_URL}/api/officers", timeout=2)
    return {**state, "accounts": r.json()["accounts"], "status": "accounts_loaded"}


def plan_attack(state: TraceState) -> TraceState:
    return {**state, "status": "planned"}


def execute_simulation(state: TraceState) -> TraceState:
    words = ["password", "123456", "sunshine", "admin123"]
    attempts = successes = 0
    for u in state["accounts"][:3]:
        for w in words:
            attempts += 1
            res = requests.post(
                f"{LAB_URL}/login", json={"username": u, "password": w}, timeout=2)
            if res.status_code == 404:
                res = requests.post(
                    f"{LAB_URL}/api/login", json={"username": u, "password": w}, timeout=2)
            if res.json().get("authenticated") is True:
                successes += 1
                break
    return {**state, "attempts": attempts, "successes": successes, "status": "completed"}


def analyse_results(state: TraceState) -> TraceState:
    if state.get("status") == "rejected":
        return state
    return {**state, "report": f"Completed: {state['successes']} cracked in {state['attempts']} attempts."}


def route_after_validate(state: TraceState):
    return "load_accounts" if state.get("status") == "validated" else "analyse_results"


g = StateGraph(TraceState)
g.add_node("validate_scope", validate_scope)
g.add_node("load_accounts", load_accounts)
g.add_node("plan_attack", plan_attack)
g.add_node("execute_simulation", execute_simulation)
g.add_node("analyse_results", analyse_results)
g.set_entry_point("validate_scope")
g.add_conditional_edges("validate_scope", route_after_validate,
                        {"load_accounts": "load_accounts", "analyse_results": "analyse_results"})
g.add_edge("load_accounts", "plan_attack")
g.add_edge("plan_attack", "execute_simulation")
g.add_edge("execute_simulation", "analyse_results")
g.add_edge("analyse_results", END)
compiled_graph = g.compile()

parser = argparse.ArgumentParser()
parser.add_argument("--bad-target", action="store_true")
parser.add_argument("--no-confirm", action="store_true")
args = parser.parse_args()

input_state = {
    "mode": "dictionary",
    "target": "http://pnld.police.uk:8000" if args.bad_target else LAB_URL,
    "max_attempts": 20,
    "confirmed": not args.no_confirm,
}
print("\nINPUT STATE:", input_state, "\n")

step = 0
for update in compiled_graph.stream(input_state, stream_mode="updates"):
    for node_name, new_state in update.items():
        step += 1
        print(f"--- Step {step}: {node_name} ---")
        for k in ("status", "server_posture", "accounts", "attempts", "successes", "error", "report"):
            if k in new_state:
                print(f"   {k:16} = {new_state[k]}")
        print()
q