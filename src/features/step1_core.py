"""Step 1 helpers, unchanged from step1_duel_table.ipynb (see that notebook for explanations)."""
import numpy as np

PITCH_L, PITCH_W = 105.0, 68.0
TACKLE_WON = {"Won", "Success In Play", "Success Out"}
FIFTY_WON = {"Won", "Success To Team"}
AERIAL_FLAG_KEYS = ("pass", "clearance", "shot", "miscontrol")
SET_PIECES = {"Corner", "Free Kick", "Throw-in"}
ONBALL = {"Pass", "Carry", "Ball Receipt*", "Shot"}

POS_GROUP = {"Goalkeeper": "GK"}
for p in ["Right Back", "Left Back", "Right Center Back", "Left Center Back", "Center Back",
          "Right Wing Back", "Left Wing Back"]:
    POS_GROUP[p] = "DEF"
for p in ["Right Defensive Midfield", "Left Defensive Midfield", "Center Defensive Midfield",
          "Right Center Midfield", "Left Center Midfield", "Center Midfield", "Right Midfield",
          "Left Midfield", "Right Attacking Midfield", "Left Attacking Midfield", "Center Attacking Midfield"]:
    POS_GROUP[p] = "MID"
for p in ["Right Wing", "Left Wing", "Right Center Forward", "Left Center Forward",
          "Center Forward", "Secondary Striker"]:
    POS_GROUP[p] = "FWD"


def has_aerial_won(e):
    return any(e.get(k, {}).get("aerial_won") for k in AERIAL_FLAG_KEYS)


def classify_duel(e):
    typ = e["type"]["name"]
    if typ == "Duel" and e["duel"]["type"]["name"] == "Aerial Lost":
        return "aerial", 0
    if has_aerial_won(e):
        return "aerial", 1
    if typ == "Duel" and e["duel"]["type"]["name"] == "Tackle":
        return "tackle", int(e["duel"].get("outcome", {}).get("name") in TACKLE_WON)
    if typ == "Dribble":
        return "take-on", int(e["dribble"]["outcome"]["name"] == "Complete")
    if typ == "50/50":
        return "50/50", int(e["50_50"]["outcome"]["name"] in FIFTY_WON)
    return None


def to_metres(loc):
    return loc[0] * PITCH_L / 120, loc[1] * PITCH_W / 80


def third(x):
    return "Def" if x < 35 else ("Mid" if x < 70 else "Att")


def channel(y):
    return "wide" if (y < 14 or y > PITCH_W - 14) else "central"


def seconds(e):
    return e["minute"] * 60 + e["second"]


def classify_delivery(pass_event):
    if pass_event is None:
        return "loose/other"
    p = pass_event["pass"]
    ptype = p.get("type", {}).get("name")
    if ptype == "Goal Kick":
        return "goal kick"
    if ptype in SET_PIECES:
        return "set piece"
    if p.get("cross"):
        return "cross"
    if p.get("height", {}).get("name") == "High Pass" and p.get("length", 0) >= 27:
        return "long ball"
    return "short/ground pass"


def pre_duel_context(e, recent, label, delivery_window=4.0):
    prior = [r for r in recent if r["timestamp"] != e["timestamp"] and r["period"] == e["period"]]
    last_pass = next((r for r in reversed(prior) if r["type"]["name"] == "Pass"
                      and seconds(e) - seconds(r) <= delivery_window), None)
    prev_team = prior[-1]["team"]["name"] if prior else None
    in_poss = 1 if label == "take-on" else int(prev_team == e["team"]["name"])
    return dict(in_possession=in_poss, delivery=classify_delivery(last_pass),
                under_pressure=int(bool(e.get("under_pressure"))))
