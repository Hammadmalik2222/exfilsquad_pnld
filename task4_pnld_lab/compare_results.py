import sqlite3

conn = sqlite3.connect("pnld_experiments.db")
rows = conn.execute("""
    SELECT id, mode, server_posture, attempts, successes, locked_accounts, elapsed_seconds
    FROM experiments ORDER BY id
""").fetchall()
conn.close()

print("\n=== ExfilSquad Task 4: Side-by-Side Attack Mode Comparison ===")
print(f"{'ID':>3} {'Mode':14} {'Posture':12} {'Attempts':>9} {'Cracked':>9} {'Locked':>7} {'Hit Rate %':>11} {'Elapsed (s)':>12} {'ms/Attempt':>11}")
print("-" * 96)
for id_, mode, posture, att, succ, lck, el in rows:
    rate = (succ / att * 100) if att else 0.0
    ms = (el / att * 1000) if att else 0.0
    print(f"{id_:3d} {mode:14} {str(posture):12} {att:9d} {f'{succ}/8':>9} {
          lck:7d} {rate:10.2f}% {el:12.3f} {ms:8.2f} ms")
