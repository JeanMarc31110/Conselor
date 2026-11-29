import json
from pathlib import Path
from cocos_spot_rebuild import rebuild_table_street, spot_ready_for_stars_advice, parse_action_buttons

path = Path(r"C:\Users\rigai\Desktop\Solvia_autonome\solvia\table_reader\captures\session-20261106-121003.decisions.jsonl")
for line in path.read_text(encoding="utf-8").splitlines():
    j = json.loads(line)
    if j.get("type") != "decision":
        continue
    t = j["state"]
    before_pot = (t.get("pots") or [{}])[0].get("amount")
    btns = [b.get("text") for b in (t.get("buttons") or []) if b.get("visible")]
    stacks = {k: v.get("stack") for k, v in (t.get("players") or {}).items()}
    rebuilt = rebuild_table_street(json.loads(json.dumps(t)))
    after_pot = (rebuilt.get("pots") or [{}])[0].get("amount")
    print("=" * 60)
    print("hand", j.get("hand"))
    print("HERO", t.get("hero_cards"), "BOARD", (t.get("boards") or {}).get("normal"))
    print("STACKS", stacks)
    print("BTNS", btns)
    print("BEFORE pot", before_pot, "bets", t.get("seat_bets"))
    print("BEFORE hist", t.get("action_history"), "pos", t.get("positions"))
    print("AFTER  pot", after_pot, "facing", rebuilt.get("stars_facing"), "ready", spot_ready_for_stars_advice(rebuilt))
    print("AFTER  bets", rebuilt.get("seat_bets"))
    print("AFTER  hist", rebuilt.get("action_history"))
    print("AFTER  pos", rebuilt.get("positions"))
    print("parsed", parse_action_buttons(rebuilt.get("buttons")))
