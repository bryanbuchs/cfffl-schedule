import itertools
import random
import re

# define divisions
divisions = {
    "A": ["Tao","Chris","Alex/Kirk","Craig"],
    "B": ["Bryan","Chuck","Jourdain","Ken"],
    "C": ["Jim","Ty","Stephen","Dave"]
}

# build all allowable (cross-division) matchups
all_games = []
for d1, t1s in divisions.items():
    for d2, t2s in divisions.items():
        if d1 < d2:
            for t1 in t1s:
                for t2 in t2s:
                    all_games.append((t1, t2))

WEEKS = 8
GAMES_PER_WEEK = len(divisions)*4 // 2  # 12 teams → 6 games

def valid_week(picks):
    seen = set()
    for a,b in picks:
        if a in seen or b in seen:
            return False
        seen |= {a,b}
    return True

def make_schedule():
    games = set(all_games)
    schedule = []
    for w in range(WEEKS):
        week = []
        tries = 0
        while len(week) < GAMES_PER_WEEK and tries < 10000:
            picks = random.sample(list(games), GAMES_PER_WEEK - len(week))
            if valid_week(week + picks):
                week = week + picks
            tries += 1
        if len(week) < GAMES_PER_WEEK:
            return None  # failed, force a restart
        schedule.append(week)
        for g in week:
            games.remove(g)
    if games:
        return None
    return schedule

# retry until we find a full schedule
while True:
    sched = make_schedule()
    if sched:
        break

# define verification function before any schedule adjustments
def verify_schedule(schedule):
    expected_teams = set(team for teams in divisions.values() for team in teams)
    seen_matchups = set()
    for w_idx, week in enumerate(schedule, 1):
        week_teams = set()
        for a, b in week:
            if a == b:
                raise ValueError(f"Week {w_idx}: team {a} playing itself")
            if a in week_teams or b in week_teams:
                dup = a if a in week_teams else b
                raise ValueError(f"Week {w_idx}: team {dup} has multiple games")
            week_teams |= {a, b}
            matchup = tuple(sorted((a, b)))
            if matchup in seen_matchups:
                raise ValueError(f"Repeated matchup across schedule: {matchup}")
            seen_matchups.add(matchup)
        if week_teams != expected_teams:
            missing = expected_teams - week_teams
            extra = week_teams - expected_teams
            raise ValueError(f"Week {w_idx}: teams mismatch. Missing: {missing}, Extra: {extra}")

# verify the full schedule
verify_schedule(sched)

# build 3 intra-division weeks (round-robin within each division)
def round_robin(teams):
    # standard circle method for even number of teams
    t = list(teams)
    n = len(t)
    rounds = []
    for i in range(n - 1):
        pairs = []
        for j in range(n // 2):
            pairs.append((t[j], t[-j - 1]))
        rounds.append(pairs)
        # rotate all except first
        t = [t[0]] + [t[-1]] + t[1:-1]
    return rounds

# collect division round-robin schedules
intra_rounds = [round_robin(teams) for teams in divisions.values()]
intra_weeks = []
for wk in range(len(intra_rounds[0])):
    week_games = []
    for div in intra_rounds:
        week_games += div[wk]
    intra_weeks.append(week_games)

# prepend and append intra-division weeks
intra_begin = intra_weeks
# shuffle order for ending intra-division weeks to avoid identical blocks
intra_end = random.sample(intra_weeks, len(intra_weeks))
# ensure ending weeks ordering is not the same as the beginning
while intra_end == intra_begin:
    intra_end = random.sample(intra_weeks, len(intra_weeks))
sched = intra_begin + sched + intra_end

# validate schedule rules
def verify_schedule(schedule):
    from itertools import combinations
    all_teams = set(team for teams in divisions.values() for team in teams)
    # intra-division matchups: each pair within each division
    all_intra = set(tuple(sorted(pair)) for teams in divisions.values() for pair in combinations(teams, 2))
    # cross-division matchups
    all_cross = set(tuple(sorted(pair)) for pair in all_games)
    seen_intra_begin = set()
    seen_cross = set()
    seen_intra_end = set()
    total_weeks = len(schedule)
    for idx, week in enumerate(schedule, start=1):
        # rule 1: each team once per week
        week_teams = set(team for m in week for team in m)
        if week_teams != all_teams:
            missing = all_teams - week_teams
            extra = week_teams - all_teams
            raise ValueError(f"Week {idx}: team count mismatch. Missing {missing}, Extra {extra}")
        week_set = set(tuple(sorted(m)) for m in week)
        # weeks 1-3: intra-division only
        if 1 <= idx <= 3:
            if not week_set <= all_intra:
                bad = week_set - all_intra
                raise ValueError(f"Week {idx}: invalid divisional games {bad}")
            seen_intra_begin |= week_set
        # weeks 4-11: cross-division only, no repeats
        elif 4 <= idx <= 11:
            if week_set & all_intra:
                bad = week_set & all_intra
                raise ValueError(f"Week {idx}: contains intra-division games {bad}")
            for m in week_set:
                if m not in all_cross:
                    raise ValueError(f"Week {idx}: invalid cross-division matchup {m}")
                if m in seen_cross:
                    raise ValueError(f"Week {idx}: repeated cross-division matchup {m}")
                seen_cross.add(m)
        # weeks 12-14: intra-division only
        else:
            if not week_set <= all_intra:
                bad = week_set - all_intra
                raise ValueError(f"Week {idx}: invalid divisional games {bad}")
            seen_intra_end |= week_set
    # final checks
    if seen_intra_begin != all_intra:
        missing = all_intra - seen_intra_begin
        raise ValueError(f"Beginning intra-weeks missing matchups {missing}")
    if seen_cross != all_cross:
        missing = all_cross - seen_cross
        raise ValueError(f"Cross-division weeks missing matchups {missing}")
    if seen_intra_end != all_intra:
        missing = all_intra - seen_intra_end
        raise ValueError(f"Ending intra-weeks missing matchups {missing}")
    return True
# verify the full schedule
verify_schedule(sched)

# write schedule.md
with open("FullSchedule.md", "w") as f:
    f.write("# Schedule\n\n")
    for i, week in enumerate(sched, 1):
        f.write(f"## Week {i}\n\n")
        for a, b in week:
            f.write(f"- {a} vs {b}\n")
        f.write("\n")

# generate individual team schedules per division
for division, teams in divisions.items():
    for team in teams:
        safe = re.sub(r"[^\w-]", "", team)
        filename = f"{division}-{safe}.md"
        with open(filename, "w") as tf:
            tf.write(f"# Schedule for {team}\n\n")
            for week_idx, week in enumerate(sched, 1):
                opp = next(b if a == team else a for a, b in week if team in (a, b))
                tf.write(f"{week_idx}. {opp}\n")