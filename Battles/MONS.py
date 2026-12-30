import io
import random
import sys
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from itertools import combinations
from pathlib import Path
from .Loopy import load_monsters, run_match_1v1, run_match_teams




def run_round_robin(data: dict, runs_per_matchup: int = 1000) -> None:
    monster_ids = list(data.keys())
    matchups = list(combinations(monster_ids, 2))

    # Overall standings per monster name
    wins = Counter()
    losses = Counter()
    draws = Counter()
    total_played = Counter()

    # Per-matchup results
    head_to_head: dict[tuple[str, str], Counter] = defaultdict(Counter)

    print(f"=== Round Robin Tournament ({len(monster_ids)} monsters, {runs_per_matchup} runs each) ===")

    for id_a, id_b in matchups:
        name_a = data[id_a]["name"]
        name_b = data[id_b]["name"]
        sample_index = random.randrange(runs_per_matchup)
        tally = head_to_head[(name_a, name_b)]

        for i in range(runs_per_matchup):
            is_sample = i == sample_index
            if is_sample:
                print(f"\n>>> [SAMPLE] {name_a} vs {name_b} - Run #{i + 1} <<<")

            winner = run_match_1v1(
                data,
                fighter_a_id=id_a,
                fighter_b_id=id_b,
                roll_hp=True,
                verbose=is_sample,
            )
            tally[winner] += 1
            total_played[name_a] += 1
            total_played[name_b] += 1

            if winner == name_a:
                wins[name_a] += 1
                losses[name_b] += 1
            elif winner == name_b:
                wins[name_b] += 1
                losses[name_a] += 1
            else:
                draws[name_a] += 1
                draws[name_b] += 1

    print("\n=== Head-to-Head Results ===")
    for (name_a, name_b), tally in head_to_head.items():
        a_w = tally[name_a]
        b_w = tally[name_b]
        d = tally["Draw"]
        print(
            f"  {name_a} vs {name_b}: "
            f"{name_a} {a_w} ({a_w / runs_per_matchup:.1%}) | "
            f"{name_b} {b_w} ({b_w / runs_per_matchup:.1%}) | "
            f"Draws {d} ({d / runs_per_matchup:.1%})"
        )

    print("\n=== Overall Tier List Leaderboard ===")
    standings = sorted(
        (data[mid]["name"] for mid in monster_ids),
        key=lambda name: wins[name] / total_played[name],
        reverse=True,
    )
    for rank, name in enumerate(standings, start=1):
        w = wins[name]
        l = losses[name]
        d = draws[name]
        t = total_played[name]
        print(f"  {rank}. {name:<20} {w / t:5.1%} win rate  ({w}W - {l}L - {d}D)")


def test_teams(
    data: dict,
    runs_per_matchup: int = 100,
    output_path: str | Path = "teams test.txt",
    min_team_size: int = 1,
    max_team_size: int = 3,
    sample_count: int = 10,
) -> None:
    monster_ids = list(data.keys())
    spawned = Counter()
    survived = Counter()
    team_wins = Counter()
    sample_logs: list[str] = []

    sample_indices = set(
        random.sample(range(runs_per_matchup), k=min(sample_count, runs_per_matchup))
    )

    for i in range(runs_per_matchup):
        size_a = random.randint(min_team_size, max_team_size)
        size_b = random.randint(min_team_size, max_team_size)
        team_a_ids = [random.choice(monster_ids) for _ in range(size_a)]
        team_b_ids = [random.choice(monster_ids) for _ in range(size_b)]

        is_sample = i in sample_indices

        if is_sample:
            buf = io.StringIO()
            with redirect_stdout(buf):
                winner, side_a, side_b = run_match_teams(
                    data,
                    team_a_ids,
                    team_b_ids,
                    roll_hp=True,
                    verbose=True,
                )
            play_by_play = buf.getvalue().strip()
        else:
            winner, side_a, side_b = run_match_teams(
                data,
                team_a_ids,
                team_b_ids,
                roll_hp=True,
                verbose=False,
            )

        team_wins[winner] += 1

        for unit in side_a + side_b:
            base_name = (
                unit.name.rsplit(" ", 1)[0]
                if unit.name[-1:].isupper() and unit.name[-2:-1] == " "
                else unit.name
            )
            spawned[base_name] += 1
            if unit.is_alive:
                survived[base_name] += 1

        if is_sample:
            a_names = ", ".join(u.name for u in side_a)
            b_names = ", ".join(u.name for u in side_b)
            survivors = ", ".join(
                f"{u.name} ({u.hp}/{u.max_hp} HP)"
                for u in side_a + side_b
                if u.is_alive
            ) or "None"
            sample_logs.append(
                f">>> [SAMPLE] Match #{i + 1}: [{a_names}] vs [{b_names}] -> {winner} | Survivors: {survivors} <<<\n"
                f"{play_by_play}\n"
            )

    lines: list[str] = [
        f"=== Random Mixed Team Test ({runs_per_matchup} matches, team size {min_team_size}-{max_team_size}) ===",
        "",
        "--- Match Outcomes ---",
    ]
    for outcome, count in team_wins.most_common():
        lines.append(f"  {outcome}: {count} ({count / runs_per_matchup:.1%})")

    lines.extend([
        "",
        "--- Monster Survival Rate ---",
    ])
    survival_rows = sorted(
        spawned.keys(),
        key=lambda m: survived[m] / spawned[m] if spawned[m] else 0.0,
        reverse=True,
    )
    for m_name in survival_rows:
        s = survived[m_name]
        t = spawned[m_name]
        pct = (s / t) * 100 if t else 0.0
        lines.append(f"  {m_name:<20} {pct:5.1f}% survived  ({s}/{t})")

    if sample_logs:
        lines.extend([
            "",
            f"--- Random Samples ({len(sample_logs)} full play-by-play matches) ---",
            "",
            *sample_logs,
        ])

    output_text = "\n".join(lines) + "\n"
    Path(output_path).write_text(output_text, encoding="utf-8")
    print(f"\nSaved team survival report to '{output_path}'.")

def update_elo(
    rating_a: float,
    rating_b: float,
    score_a: float,
    k: float = 24.0,
) -> tuple[float, float]:
    """score_a: 1.0 if A wins, 0.0 if B wins, 0.5 for a draw."""
    expected_a = 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))
    expected_b = 1.0 - expected_a
    new_a = rating_a + k * (score_a - expected_a)
    new_b = rating_b + k * ((1.0 - score_a) - expected_b)
    return new_a, new_b


def _print_progress(current: int, total: int, width: int = 30) -> None:
    """Prints a single-line in-place progress bar in the terminal."""
    ratio = current / total if total else 1.0
    filled = int(width * ratio)
    bar = "#" * filled + "-" * (width - filled)
    sys.stdout.write(f"\r  Progress: [{bar}] {ratio * 100:5.1f}% ({current}/{total})")
    sys.stdout.flush()
    if current == total:
        sys.stdout.write("\n")


def run_elo_tournament(
    data: dict,
    total_matches: int = 5000,
    start_rating: float = 1200.0,
    k_factor: float = 24.0,
    verbose_sample: bool = True,
    output_path: str | Path = "elo_rankings.txt",
) -> dict[str, float]:
    monster_ids = list(data.keys())
    if len(monster_ids) < 2:
        print("Need at least 2 monsters to run an Elo tournament.")
        return {}

    ratings: dict[str, float] = {
        data[mid]["name"]: start_rating for mid in monster_ids
    }
    wins = Counter()
    losses = Counter()
    draws = Counter()
    played = Counter()

    sample_index = random.randrange(total_matches) if verbose_sample else -1
    sample_log = ""

    # Update the bar roughly 100 times so printing doesn't slow down fast runs
    update_step = max(1, total_matches // 100)

    print(f"=== Elo Tournament ({len(monster_ids)} monsters, {total_matches} matches, K={k_factor}) ===")

    for i in range(total_matches):
        id_a, id_b = random.sample(monster_ids, 2)
        name_a = data[id_a]["name"]
        name_b = data[id_b]["name"]
        is_sample = i == sample_index

        if is_sample:
            buf = io.StringIO()
            with redirect_stdout(buf):
                winner = run_match_1v1(
                    data,
                    fighter_a_id=id_a,
                    fighter_b_id=id_b,
                    roll_hp=True,
                    verbose=True,
                )
            sample_log = (
                f">>> [SAMPLE] {name_a} ({ratings[name_a]:.0f}) vs "
                f"{name_b} ({ratings[name_b]:.0f}) - Match #{i + 1} <<<\n"
                f"{buf.getvalue().strip()}"
            )
        else:
            winner = run_match_1v1(
                data,
                fighter_a_id=id_a,
                fighter_b_id=id_b,
                roll_hp=True,
                verbose=False,
            )

        played[name_a] += 1
        played[name_b] += 1

        if winner == name_a:
            score_a = 1.0
            wins[name_a] += 1
            losses[name_b] += 1
        elif winner == name_b:
            score_a = 0.0
            wins[name_b] += 1
            losses[name_a] += 1
        else:
            score_a = 0.5
            draws[name_a] += 1
            draws[name_b] += 1

        ratings[name_a], ratings[name_b] = update_elo(
            ratings[name_a],
            ratings[name_b],
            score_a,
            k=k_factor,
        )

        done = i + 1
        if done % update_step == 0 or done == total_matches:
            _print_progress(done, total_matches)

    # Build metadata lookup
    meta_by_name = {
        cfg["name"]: (
            cfg.get("challenge_rating", "?"),
            cfg.get("source", "?").upper(),
        )
        for cfg in data.values()
    }

    # Build the report text for the external file
    lines: list[str] = [
        f"=== Elo Tournament ({len(monster_ids)} monsters, {total_matches} matches, K={k_factor}) ===",
        "",
    ]

    if sample_log:
        lines.extend([sample_log, ""])

    lines.append("=== Elo Leaderboard ===")
    standings = sorted(ratings.items(), key=lambda item: item[1], reverse=True)
    for rank, (name, elo) in enumerate(standings, start=1):
        w, l, d, p = wins[name], losses[name], draws[name], played[name]
        win_pct = (w / p) * 100 if p else 0.0
        cr, src = meta_by_name.get(name, ("?", "?"))
        lines.append(
            f"{rank:>2}. {name:<20} [CR {cr:<3} | {src:<4}]  "
            f"{elo:6.1f} Elo  ({w}W - {l}L - {d}D | {win_pct:.1f}%)"
        )

    by_source: dict[str, list[float]] = defaultdict(list)
    by_cr: dict[str, list[float]] = defaultdict(list)
    for name, elo in ratings.items():
        cr, src = meta_by_name.get(name, ("?", "?"))
        by_source[src].append(elo)
        by_cr[str(cr)].append(elo)

    lines.extend(["", "=== Average Elo by Source ==="])
    for src, elos in sorted(by_source.items(), key=lambda kv: sum(kv[1]) / len(kv[1]), reverse=True):
        avg = sum(elos) / len(elos)
        lines.append(f"  {src:<5} {avg:6.1f} avg Elo  ({len(elos)} monsters)")

    lines.extend(["", "=== Average Elo by CR ==="])
    cr_order = {"1/4": 0.25, "1/2": 0.5}
    for cr, elos in sorted(
        by_cr.items(),
        key=lambda kv: cr_order.get(kv[0], float(kv[0]) if kv[0].replace(".", "", 1).isdigit() else 99),
    ):
        avg = sum(elos) / len(elos)
        lines.append(f"  CR {cr:<4} {avg:6.1f} avg Elo  ({len(elos)} monsters)")

    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved full Elo report to '{output_path}'.")

    return ratings
    
if __name__ == "__main__":
    data = load_monsters("Lists/monsters.json")
    # Guarantees ~250 matches per monster no matter how big the JSON gets
    matches_per_monster = 250
    total_matches = (len(data) * matches_per_monster) // 2
    run_elo_tournament(data, total_matches=total_matches, k_factor=24.0)
    #run_round_robin(data, runs_per_matchup=10000)
    #test_teams(data, runs_per_matchup=100) # the output needs to add each match Perhaps 100 is to many samples so at least 10?


# if __name__ == "__main__":
#     data = load_monsters("Lists/monsters.json")
#     match1_wins = Counter()
# 
#     runs = 10000
#     sample_index = random.randrange(runs)
# 
#     for i in range(runs):
#         is_sample = i == sample_index
# 
#         if is_sample:
#             print(f"\n>>> [SAMPLE] 1v1 Match - Run #{i + 1} <<<")
#         match1_wins[run_match_1v1(data, verbose=is_sample)] += 1
# 
#     print(f"\n=== 1v1 Match Tally ({runs} runs) ===")
#     for name, wins in match1_wins.most_common():
#         print(f"  {name}: {wins} ({wins / runs:.1%})")