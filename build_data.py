"""
CAC_post7 — Harry Kane / England evolution (WC2018 -> Euro2020 -> WC2022 -> Euro2024).

Fetches every England match + event set from StatsBomb open data (cached to
england_events.pkl), then computes Kane's per-tournament profile for the reel:
scoring, xG, penalties, finishing zones, creation, touch geography, retention.

Outputs web/kane.json.

    python3 build_data.py            # fetch (or use cache) + compute + export
    python3 build_data.py --refetch  # force re-download of events
"""
import warnings; warnings.filterwarnings('ignore')
import os, sys, json, math
import numpy as np
import pandas as pd
from statsbombpy import sb

REFETCH = '--refetch' in sys.argv
EVENTS_PKL = 'england_events.pkl'
MATCHES_PKL = 'england_matches.pkl'

# ---- tournaments (competition_id, season_id) -> label/key/order ----
TOURS = [
    ('WC2018',   'World Cup 2018', 43,   3, 0),
    ('EURO2020', 'Euro 2020',      55,  43, 1),
    ('WC2022',   'World Cup 2022', 43, 106, 2),
    ('EURO2024', 'Euro 2024',      55, 282, 3),
]
GOAL = np.array([120.0, 40.0])  # attacking goal centre, StatsBomb 120x80


def dist_to_goal(loc):
    return math.hypot(GOAL[0] - loc[0], GOAL[1] - loc[1])


# -------------------------------------------------- fetch + cache --------
def load_events():
    if os.path.exists(EVENTS_PKL) and os.path.exists(MATCHES_PKL) and not REFETCH:
        print('Using cached events.')
        return pd.read_pickle(MATCHES_PKL), pd.read_pickle(EVENTS_PKL)

    all_m = []
    for key, label, cid, sid, _ in TOURS:
        m = sb.matches(competition_id=cid, season_id=sid)
        m = m[(m.home_team == 'England') | (m.away_team == 'England')].copy()
        m['tkey'], m['tlabel'] = key, label
        all_m.append(m)
        print(f'{label}: {len(m)} England matches')
    matches = pd.concat(all_m, ignore_index=True).sort_values('match_date')

    ev = {}
    for _, r in matches.iterrows():
        e = sb.events(match_id=r.match_id)
        e['match_id'] = r.match_id
        ev[r.match_id] = e
        print(f'  events {r.match_id}  {r.home_team} v {r.away_team}  ({len(e)})')
    events = {mid: e for mid, e in ev.items()}
    matches.to_pickle(MATCHES_PKL)
    pd.to_pickle(events, EVENTS_PKL)
    print(f'Cached {len(events)} match event sets.')
    return matches, events


# -------------------------------------------------- minutes -------------
def kane_minutes(mid, e):
    """Approx Kane minutes from his own events + a sub-off marker."""
    k = e[e.player == 'Harry Kane']
    if k.empty:
        return 0.0
    match_end = float(e[e.period < 5].minute.max() + 1)
    # was Kane subbed off? look for Substitution where he is the player
    off = e[(e.type == 'Substitution') & (e.player == 'Harry Kane')]
    first = k.minute.min() + k[k.minute == k.minute.min()].second.min() / 60.0
    start = 0.0 if first < 3 else float(first)  # started vs came on
    if not off.empty:
        end = float(off.iloc[0].minute + off.iloc[0].second / 60.0)
    else:
        end = match_end
    return max(end - start, 0.0)


# -------------------------------------------------- per tournament ------
def progressive(p):
    """Completed pass that moves ball >=10y closer to goal (opp-half bias)."""
    if p.pass_outcome is not None and isinstance(p.pass_outcome, str):
        return False
    s, en = p.location, p.pass_end_location
    if not isinstance(s, list) or not isinstance(en, list):
        return False
    return dist_to_goal(en) <= dist_to_goal(s) - 10.0


def zone(loc):
    x, y = loc[0], loc[1]
    in_box = x >= 102 and 18 <= y <= 62
    in_six = x >= 114 and 30 <= y <= 50
    if in_six:
        return 'six'
    if in_box:
        return 'box'
    return 'out'


def compute():
    matches, events = load_events()
    out = {'tournaments': [], 'shots': [], 'goal_locs': [], 'touch_locs': {}}

    for key, label, cid, sid, order in TOURS:
        ms = matches[matches.tkey == key]
        mids = ms.match_id.tolist()
        mins = sum(kane_minutes(m, events[m]) for m in mids)

        # gather Kane events across the tournament
        kev = pd.concat([events[m][events[m].player == 'Harry Kane'] for m in mids],
                        ignore_index=True)
        recv = pd.concat([events[m][events[m].pass_recipient == 'Harry Kane'] for m in mids],
                         ignore_index=True)

        shots = kev[kev.type == 'Shot']
        goals = shots[shots.shot_outcome == 'Goal']
        pens = goals[goals.shot_type == 'Penalty']
        xg = float(shots.shot_statsbomb_xg.fillna(0).sum())
        npg = goals[goals.shot_type != 'Penalty']
        npxg = float(shots[shots.shot_type != 'Penalty'].shot_statsbomb_xg.fillna(0).sum())

        # finishing zones (goal locations)
        zc = {'six': 0, 'box': 0, 'out': 0}
        for _, g in goals.iterrows():
            zc[zone(g.location)] += 1
            out['goal_locs'].append(dict(t=key, x=float(g.location[0]), y=float(g.location[1]),
                                         pen=bool(g.shot_type == 'Penalty'),
                                         xg=round(float(g.shot_statsbomb_xg or 0), 3)))
        for _, s in shots.iterrows():
            out['shots'].append(dict(t=key, x=float(s.location[0]), y=float(s.location[1]),
                                     xg=round(float(s.shot_statsbomb_xg or 0), 3),
                                     goal=bool(s.shot_outcome == 'Goal'),
                                     pen=bool(s.shot_type == 'Penalty')))

        # passing / creation
        passes = kev[kev.type == 'Pass']
        completed = passes[passes.pass_outcome.isna()]
        assists = passes[passes.pass_goal_assist == True] if 'pass_goal_assist' in passes else passes[[]]
        n_assist = int(passes.get('pass_goal_assist', pd.Series(dtype=bool)).fillna(False).sum())
        n_kp = int(passes.get('pass_shot_assist', pd.Series(dtype=bool)).fillna(False).sum()) + n_assist
        n_prog = int(sum(progressive(p) for _, p in passes.iterrows()))
        pass_pct = round(100 * len(completed) / max(len(passes), 1), 1)

        # dribbles
        drib = kev[kev.type == 'Dribble']
        drib_ok = drib[drib.dribble_outcome == 'Complete'] if 'dribble_outcome' in drib else drib[[]]
        drib_pct = round(100 * len(drib_ok) / max(len(drib), 1), 1) if len(drib) else 0.0

        # touches = location-bearing events (for geography)
        TOUCH_TYPES = {'Pass', 'Ball Receipt*', 'Carry', 'Shot', 'Dribble',
                       'Miscontrol', 'Dribbled Past', 'Foul Won', 'Clearance'}
        touches = kev[kev.type.isin(TOUCH_TYPES) & kev.location.notna()]
        tlocs = [[round(float(l[0]), 1), round(float(l[1]), 1)] for l in touches.location]
        out['touch_locs'][key] = tlocs
        tx = np.array([l[0] for l in tlocs]); ty = np.array([l[1] for l in tlocs])
        avg_x, avg_y = (float(tx.mean()), float(ty.mean())) if len(tx) else (60.0, 40.0)
        # thirds
        def0 = int((tx < 40).sum()); mid0 = int(((tx >= 40) & (tx < 80)).sum()); fin0 = int((tx >= 80).sum())
        tot0 = max(def0 + mid0 + fin0, 1)

        # pressures / receipts / carries (off-ball + involvement proxies)
        n_press = int((kev.type == 'Pressure').sum())
        n_recv = int(len(recv[recv.pass_outcome.isna()]) if 'pass_outcome' in recv else len(recv))
        n_carry = int((kev.type == 'Carry').sum())

        g = len(goals)
        rec = dict(
            key=key, label=label, order=order, matches=len(mids),
            minutes=round(mins, 1), nineties=round(mins / 90.0, 2),
            goals=g, pens=len(pens), open_goals=len(npg),
            pen_pct=round(100 * len(pens) / max(g, 1), 1),
            g90=round(g / max(mins / 90.0, 1e-9), 2),
            xg=round(xg, 2), npxg=round(npxg, 2),
            g_minus_xg=round(g - xg, 2), npg_minus_npxg=round(len(npg) - npxg, 2),
            zones=dict(six=zc['six'], box=zc['box'], out=zc['out']),
            assists=n_assist, key_passes=n_kp, prog_passes=n_prog,
            pass_pct=pass_pct, n_passes=len(passes),
            drib_pct=drib_pct, n_drib=len(drib),
            avg_x=round(avg_x, 1), avg_y=round(avg_y, 1),
            third_def=def0, third_mid=mid0, third_fin=fin0,
            third_def_pct=round(100 * def0 / tot0, 1),
            third_mid_pct=round(100 * mid0 / tot0, 1),
            third_fin_pct=round(100 * fin0 / tot0, 1),
            pressures=n_press, receipts=n_recv, carries=n_carry,
            n_touches=len(tlocs),
        )
        out['tournaments'].append(rec)
        print(f"{label:14s} {len(mids)}m {mins:5.0f}min | G {g} (pen {len(pens)}) xG {xg:.2f} "
              f"g90 {rec['g90']:.2f} | A {n_assist} KP {n_kp} PP {n_prog} | "
              f"avgX {avg_x:.1f} fin% {rec['third_fin_pct']:.0f} | pass% {pass_pct}")

    os.makedirs('web', exist_ok=True)
    json.dump(out, open('web/kane.json', 'w'), ensure_ascii=False)
    print('\nWrote web/kane.json')
    # career totals
    T = out['tournaments']
    print('CAREER: G', sum(t['goals'] for t in T), 'A', sum(t['assists'] for t in T),
          'xG', round(sum(t['xg'] for t in T), 1), 'KP', sum(t['key_passes'] for t in T),
          'PP', sum(t['prog_passes'] for t in T))


if __name__ == '__main__':
    compute()
