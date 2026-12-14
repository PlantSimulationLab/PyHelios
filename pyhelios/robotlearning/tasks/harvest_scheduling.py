"""
Which arm of a multi-level harvester picks which fruit, and when, as the harvester drives along a row at constant speed.

The harvester's arms are stacked: arm 0 is the lowest, and adjacent arms always keep at least level_gap between them (they cannot pass
each other), so arm a's cup is at least (b - a) * level_gap below arm b's. All arms reach the same stretch of the row: side_travel
either side of the platform's center. A fruit at along-row position y can be picked while it is within that stretch: from
(y - platform_y - side_travel) / speed to (y - platform_y + side_travel) / speed seconds from now.

A pick is a job: the arm, having reached the fruit's height and place, extends, pulls the fruit off, retracts and lets it go into its
level's tray. The arm must be back out of the canopy before the fruit's place leaves its reach (until then it keeps pace with the row),
so the job's latest start is its deadline less the time to extend, pull and retract. Each arm does one job at a time. A job holds its
fruit's height from when the arm sets off for it, early enough to get there, until it is done; two arms may hold heights at the same
time only if they keep the levels' gaps. Until it sets off, an arm waits in the middle of the room its neighbors leave it, so that an
arm whose next fruit is still far off does not park at that fruit's height in a neighbor's way.

schedule() maximizes the number of fruit picked, exactly for the fruit in its horizon, with the constraint solver CP-SAT (OR-Tools):
each fruit is an optional job on each arm that can reach its height, with no-overlap and gap conditions between jobs. It is meant to be
re-solved on events (an arm finishing or failing a pick) as a rolling-horizon scheduler, committing only each arm's next job, as the
literature on multi-arm harvesters and stochastic orienteering suggests; greedy_schedule() is the fallback when the solver has no
answer in time. upper_bound() bounds what any schedule could pick from a set of fruit.

The single-arm and fixed-interval special cases are the problems of Mann et al. (2016, J. Optim. Theory Appl. 168:246; J. Intell.
Robot. Syst. 82:399) and Zion et al. (2014, Comput. Electron. Agric. 103:75); their optimal greedy algorithms assume arms that each have
their own stretch of the row, never interfere, and take longer per pick than a fruit stays in reach, none of which holds here.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import math

import numpy as np

#: Time resolution of the solver's integer times, in seconds
TICK = 0.05


@dataclass
class SchedulerSettings:
    """The harvester as the scheduler sees it"""
    #: Each arm's reach either side of the platform's center along the row, in meters
    side_travel: float
    #: Least distance between adjacent levels, in meters
    level_gap: float
    #: (lowest, highest) cup height of each arm, from the bottom arm up
    level_ranges: Sequence[Tuple[float, float]]
    #: Speed of each arm joint, in m/s
    max_speed: float
    #: Where the arms' plane is along x: a fruit's extension is its x less this
    plane_x: float
    #: Seconds a pull takes once the cup holds the fruit, and seconds to seal on it and to let it go into the tray
    pull_seconds: float = 2.5
    seal_seconds: float = 0.5
    deliver_seconds: float = 0.4
    #: Seconds to line up with a fruit along the row besides any change of height (the arm moves along the row while it changes height)
    line_up_seconds: float = 0.75
    #: Fruit entering reach later than this many seconds from now are left for later solves: about three picks per arm, enough when
    #: only each arm's next pick is committed and the plan is solved again as picks finish
    horizon_seconds: float = 20.0
    #: Wall-clock limit of each solve, in seconds, and the solver's worker threads
    time_limit: float = 0.1
    workers: int = 1
    #: Reward (in fruit) for keeping a fruit on the arm the previous plan gave it, which keeps successive plans from churning
    keep_bonus: float = 0.05

    def __post_init__(self):
        if not (self.side_travel > 0 and self.level_gap >= 0 and self.max_speed > 0 and len(self.level_ranges) >= 1):
            raise ValueError("SchedulerSettings needs side_travel > 0, level_gap >= 0, max_speed > 0 and at least one level range")
        for name in ("pull_seconds", "seal_seconds", "deliver_seconds", "line_up_seconds", "horizon_seconds", "time_limit", "keep_bonus"):
            if not getattr(self, name) >= 0:
                raise ValueError(f"SchedulerSettings.{name} must not be negative, got {getattr(self, name)}")

    @property
    def arm_count(self) -> int:
        return len(self.level_ranges)


@dataclass
class Fruit:
    """A fruit that may be picked: its identifier and position (x toward the trees, y along the row, z up)"""
    id: int
    x: float
    y: float
    z: float


@dataclass
class ArmState:
    """An arm as the scheduler starts from"""
    #: Cup height now, or where the arm will be when it is free
    height: float
    #: Seconds from now until the arm is free (0 if it is free now)
    free_in: float = 0.0
    #: The fruit the arm is picking now, which the solve leaves to it, or None
    busy_with: Optional[int] = None
    #: The fruit the arm has set off for (and not yet got hold of), or None: if the solve keeps it for the arm, it sets off now, so that the
    #: arm is not sent back to wait
    heading_for: Optional[int] = None


@dataclass
class Job:
    """
    A fruit given to an arm, in seconds from now: when the arm sets off for the fruit's height (until then it waits as an arm with no job
    does, in the middle of the room its neighbors leave it), when it starts on the fruit (having reached its height and place), and when it
    finishes delivering it. From setting off until finishing, the arm is at or on its way to the fruit's height.
    """
    fruit: int
    arm: int
    start: float
    end: float
    depart: float = 0.0


@dataclass
class Plan:
    """The jobs of every arm in order, and how the plan was found"""
    jobs: Dict[int, List[Job]] = field(default_factory=dict)
    status: str = ""
    solve_seconds: float = 0.0

    def next_job(self, arm: int) -> Optional[Job]:
        jobs = self.jobs.get(arm, [])
        return jobs[0] if jobs else None

    @property
    def picked(self) -> int:
        return sum(len(j) for j in self.jobs.values())


def reach_window(fruit: Fruit, platform_y: float, speed: float, side_travel: float) -> Tuple[float, float]:
    """Seconds from now when the fruit enters and leaves the arms' reach along the row (the entry may be negative: already in reach)"""
    return (fruit.y - platform_y - side_travel) / speed, (fruit.y - platform_y + side_travel) / speed


def pick_times(fruit: Fruit, settings: SchedulerSettings) -> Tuple[float, float]:
    """
    Seconds from the start of a pick until the arm is back out of the canopy with the fruit (which must happen before the fruit's place
    leaves the arm's reach along the row: the arm keeps pace with the row while it is in the canopy, and cannot once it runs out of
    travel), and until the fruit is delivered into the tray
    """
    extension = max(fruit.x - settings.plane_x, 0.0)
    reach = extension / settings.max_speed
    out = reach + settings.seal_seconds + settings.pull_seconds + reach
    return out, out + settings.deliver_seconds


def travel_seconds(from_height: float, to_height: float, settings: SchedulerSettings) -> float:
    """Seconds between one job's end and the next's start on an arm: the change of height, and lining up along the row meanwhile"""
    return max(abs(to_height - from_height) / settings.max_speed, settings.line_up_seconds)


def can_reach(arm: int, height: float, settings: SchedulerSettings) -> bool:
    low, high = settings.level_ranges[arm]
    return low <= height <= high


#: How far inside the levels' gap an arm's height now may be and still count as clear of a neighbor (the levels' stops are not rigid)
NOW_SLACK = 0.01


def heights_compatible(arm_a: int, height_a: float, arm_b: int, height_b: float, settings: SchedulerSettings, slack: float = 0.0) -> bool:
    """
    Whether arms a and b can hold these heights at the same time: the higher-numbered arm must be at least the levels' gaps above (less
    slack)
    """
    if arm_a == arm_b:
        return False
    if arm_a > arm_b:
        arm_a, height_a, arm_b, height_b = arm_b, height_b, arm_a, height_a
    return height_b - height_a >= (arm_b - arm_a) * settings.level_gap - slack - 1e-9


def _candidates(fruits: Sequence[Fruit], platform_y: float, speed: float, settings: SchedulerSettings, horizon: float):
    """Each fruit that can still be picked within the horizon, with its window, its pick times and the latest start that detaches it in reach"""
    out = []
    for fruit in fruits:
        enter, leave = reach_window(fruit, platform_y, speed, settings.side_travel)
        detach, total = pick_times(fruit, settings)
        earliest, latest = max(enter, 0.0), leave - detach
        if latest < earliest or enter > horizon:
            continue
        out.append((fruit, earliest, latest, total))
    return out


def schedule(fruits: Sequence[Fruit], arms: Sequence[ArmState], platform_y: float, speed: float, settings: SchedulerSettings,
             previous: Optional[Dict[int, int]] = None, horizon: Optional[float] = None) -> Plan:
    """
    The plan that picks the most fruit in the horizon (settings.horizon_seconds), found by CP-SAT within settings.time_limit. Arms busy
    with a pick (ArmState.busy_with) keep it: the solve starts them when they are free, and keeps other arms' conflicting jobs out of the
    way until then. previous maps fruit to the arm an earlier plan gave it, which the solve prefers to keep.

    A job holds its fruit's height from when its arm sets off for it (Job.depart, which the plan chooses, no sooner than the arm's previous
    job ends) until it is done, and no two arms hold heights that break the levels' gaps at the same time; a pick under way holds its
    height until it is done. So an arm whose next fruit is still far off does not park at the fruit's height on top of its neighbors' work:
    until it sets off it waits as an arm with no job does, which the model leaves out and the harvester moves to the middle of the room
    its neighbors leave it. The solver starts from
    greedy_schedule()'s plan, and whichever of the two picks more is returned, so a solve cut short by its time limit is never worse than
    greedy. The status says which: "optimal" (proven), "feasible" (the solver's best in time), or "greedy".
    """
    import time
    from ortools.sat.python import cp_model

    if len(arms) != settings.arm_count:
        raise ValueError(f"schedule() needs one ArmState per arm ({settings.arm_count}), got {len(arms)}")
    if not speed > 0:
        raise ValueError(f"schedule() needs a positive platform speed, got {speed}")
    started = time.perf_counter()
    horizon = settings.horizon_seconds if horizon is None else horizon
    busy = {arm.busy_with for arm in arms if arm.busy_with is not None}
    candidates = [c for c in _candidates(fruits, platform_y, speed, settings, horizon) if c[0].id not in busy]
    previous = previous or {}
    if not candidates:
        return Plan({a: [] for a in range(settings.arm_count)}, "no fruit", time.perf_counter() - started)

    up = lambda seconds: int(math.ceil(seconds / TICK - 1e-9))
    down = lambda seconds: int(math.floor(seconds / TICK + 1e-9))
    model = cp_model.CpModel()
    # No job can end later than its latest start plus its duration
    end_of_horizon = max(down(latest) + up(total) for _, _, latest, total in candidates) + 1
    jobs = {}  # (fruit index, arm) -> (present, start, end)
    windows = {}  # (fruit index, arm) -> (earliest start, latest start, duration), in ticks
    for i, (fruit, earliest, latest, total) in enumerate(candidates):
        options = []
        for a in range(settings.arm_count):
            if not can_reach(a, fruit.z, settings):
                continue
            # In ticks as the constraints below round them: setting off once free, then moving to the fruit's height
            free = up(arms[a].free_in) if arms[a].free_in > 0 else 0
            first = max(up(earliest), free + up(travel_seconds(arms[a].height, fruit.z, settings)))
            if first > down(latest):
                continue
            present = model.NewBoolVar(f"f{i}a{a}")
            start = model.NewIntVar(first, down(latest), f"s{i}a{a}")
            end = model.NewIntVar(0, end_of_horizon, f"e{i}a{a}")
            model.Add(end == start + up(total))
            jobs[(i, a)] = (present, start, end)
            windows[(i, a)] = (first, down(latest), up(total))
            options.append(present)
        if options:
            model.AddAtMostOne(options)

    # When each job's arm sets off for its height, leaving time for the move there before it starts. Until it sets off the arm waits in
    # the middle of its room, which the model does not know, so the move is allowed for from the arm's height now and from the height of
    # each job of its own before this one (see order())
    depart = {}
    for (i, a), (present, start, end) in jobs.items():
        depart[(i, a)] = model.NewIntVar(0, windows[(i, a)][1], f"d{i}a{a}")
        # Only for a job the plan makes: an option it leaves out must not constrain anything
        model.Add(start >= depart[(i, a)] + up(travel_seconds(arms[a].height, candidates[i][0].z, settings))).OnlyEnforceIf(present)
        free = up(arms[a].free_in) if arms[a].free_in > 0 else 0
        model.Add(depart[(i, a)] >= free).OnlyEnforceIf(present)
        if candidates[i][0].id == arms[a].heading_for:
            model.Add(depart[(i, a)] == 0).OnlyEnforceIf(present)

    def order(key_a, key_b, gap_ticks, name):
        """
        If both jobs happen, their holds [depart, end] do not overlap: b sets off once a is done (and starts gap_ticks[0] after setting off),
        or the other way round. Orders their windows already settle need no choice, and jobs that cannot happen in either order cannot both
        happen.
        """
        (pa, sa, ea), (pb, sb, eb) = jobs[key_a], jobs[key_b]
        lo_a, hi_a, d_a = windows[key_a]
        lo_b, hi_b, d_b = windows[key_b]
        b_after_possible = hi_b >= lo_a + d_a + gap_ticks[0]
        a_after_possible = hi_a >= lo_b + d_b + gap_ticks[1]

        def b_after(lits):
            model.Add(depart[key_b] >= ea).OnlyEnforceIf(lits)
            if gap_ticks[0]:
                model.Add(sb >= depart[key_b] + gap_ticks[0]).OnlyEnforceIf(lits)

        def a_after(lits):
            model.Add(depart[key_a] >= eb).OnlyEnforceIf(lits)
            if gap_ticks[1]:
                model.Add(sa >= depart[key_a] + gap_ticks[1]).OnlyEnforceIf(lits)

        if not b_after_possible and not a_after_possible:
            model.AddBoolOr([pa.Not(), pb.Not()])
        elif not a_after_possible:
            b_after([pa, pb])
        elif not b_after_possible:
            a_after([pa, pb])
        else:
            before = model.NewBoolVar(name)
            b_after([before, pa, pb])
            a_after([before.Not(), pa, pb])

    keys = list(jobs)
    for n, (i, a) in enumerate(keys):
        for (j, b) in keys[n + 1:]:
            if i == j:
                continue
            fi, fj = candidates[i][0], candidates[j][0]
            if a == b:
                order((i, a), (j, b), (up(travel_seconds(fi.z, fj.z, settings)), up(travel_seconds(fj.z, fi.z, settings))), f"o{i}_{j}a{a}")
            elif not heights_compatible(a, fi.z, b, fj.z, settings):
                order((i, a), (j, b), (0, 0), f"x{i}a{a}_{j}a{b}")
    # A pick under way holds its arm's height until it is done: other arms set off for conflicting heights only after that
    for a, arm in enumerate(arms):
        if arm.busy_with is None or arm.free_in <= 0:
            continue
        for (i, b), (present, start, end) in jobs.items():
            if b != a and not heights_compatible(a, arm.height, b, candidates[i][0].z, settings, slack=NOW_SLACK):
                model.Add(depart[(i, b)] >= up(arm.free_in)).OnlyEnforceIf(present)

    # The most fruit; then keep the previous plan's arms; then finish early. A fruit outweighs every job's latest end together, so that
    # finishing other jobs sooner can never be worth dropping one.
    scale = len(jobs) * end_of_horizon + 1
    objective = []
    for (i, a), (present, start, end) in jobs.items():
        bonus = settings.keep_bonus if previous.get(candidates[i][0].id) == a else 0.0
        objective.append(int(round(scale * (1.0 + bonus))) * present)
        objective.append(-1 * end)
    model.Maximize(sum(objective))
    # Start the search from the greedy plan, which is feasible for the model (its times rounded up to ticks)
    greedy = greedy_schedule(fruits, arms, platform_y, speed, settings, horizon)
    index = {c[0].id: i for i, c in enumerate(candidates)}
    hinted = {(index[job.fruit], job.arm): job for jobs_of_arm in greedy.jobs.values() for job in jobs_of_arm if job.fruit in index}
    for key, (present, start, end) in jobs.items():
        model.AddHint(present, key in hinted)
        if key in hinted:
            model.AddHint(start, int(round(hinted[key].start / TICK)))
            model.AddHint(depart[key], int(round(hinted[key].depart / TICK)))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = settings.time_limit
    solver.parameters.num_workers = settings.workers
    status = solver.Solve(model)
    solved = status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    if not solved or sum(solver.Value(p) for p, _, _ in jobs.values()) < greedy.picked:
        greedy.status = "greedy"
        greedy.solve_seconds = time.perf_counter() - started
        return greedy
    plan = Plan({a: [] for a in range(settings.arm_count)}, "optimal" if status == cp_model.OPTIMAL else "feasible", 0.0)
    for (i, a), (present, start, end) in jobs.items():
        if solver.Value(present):
            plan.jobs[a].append(Job(candidates[i][0].id, a, solver.Value(start) * TICK, solver.Value(end) * TICK, solver.Value(depart[(i, a)]) * TICK))
    for a in plan.jobs:
        plan.jobs[a].sort(key=lambda job: job.start)
    plan.solve_seconds = time.perf_counter() - started
    return plan


def greedy_schedule(fruits: Sequence[Fruit], arms: Sequence[ArmState], platform_y: float, speed: float, settings: SchedulerSettings,
                    horizon: Optional[float] = None) -> Plan:
    """
    Earliest deadline first: fruit in order of their latest start, each given to the arm that can finish it soonest, leaving for it no
    sooner than it must for the heights the arms hold (as in schedule()) never to break the levels' gaps. Fast, and not optimal; the
    fallback and baseline for schedule(). Its times are whole ticks, rounded as schedule() rounds them, so that its plan is a solution of
    schedule()'s model (from which the solver starts).
    """
    up = lambda seconds: math.ceil(seconds / TICK - 1e-9) * TICK
    down = lambda seconds: math.floor(seconds / TICK + 1e-9) * TICK
    horizon = settings.horizon_seconds if horizon is None else horizon
    busy = {arm.busy_with for arm in arms if arm.busy_with is not None}
    heading = {arm.heading_for for arm in arms if arm.heading_for is not None}
    # The fruit arms have set off for first, so that they can keep them; then earliest deadline first
    candidates = sorted((c for c in _candidates(fruits, platform_y, speed, settings, horizon) if c[0].id not in busy),
                        key=lambda c: (c[0].id not in heading, c[2]))
    free = [up(arm.free_in) if arm.free_in > 0 else 0.0 for arm in arms]
    heights = [[arm.height] for arm in arms]  # the heights an arm may set off from: its height now, and each of its jobs' so far
    plan = Plan({a: [] for a in range(settings.arm_count)}, "greedy")
    placed = []  # (arm, height, from, until, slack) of the heights held: each job's from setting off until done, and the picks under way
    for a, arm in enumerate(arms):
        if arm.busy_with is not None and arm.free_in > 0:
            placed.append((a, arm.height, 0.0, free[a], NOW_SLACK))
    for fruit, earliest, latest, total in candidates:
        earliest, latest, total = up(earliest), down(latest), up(total)
        best = None
        for a in range(settings.arm_count):
            if not can_reach(a, fruit.z, settings):
                continue
            move = max(up(travel_seconds(h, fruit.z, settings)) for h in heights[a])
            start = max(earliest, free[a] + move)
            if fruit.id == arms[a].heading_for:
                # Already on its way: it holds the fruit's height from now, and cannot wait for other arms
                if start <= latest and all(b == a or not (f < start + total - 1e-9 and 0.0 < u - 1e-9) or heights_compatible(a, fruit.z, b, h, settings, slack)
                                           for b, h, f, u, slack in placed):
                    if best is None or start + total < best[1] + best[2]:
                        best = (a, start, total, start)
                continue
            # Set off as late as the start allows; wait for other arms' conflicting holds to end before setting off
            moved = True
            while moved and start <= latest:
                moved = False
                for b, h, f, u, slack in placed:
                    if b != a and f < start + total - 1e-9 and start - move < u - 1e-9 and not heights_compatible(a, fruit.z, b, h, settings, slack):
                        start, moved = u + move, True
            if start <= latest and (best is None or start + total < best[1] + best[2]):
                best = (a, start, total, move)
        if best is None:
            continue
        a, start, total, move = best
        plan.jobs[a].append(Job(fruit.id, a, start, start + total, start - move))
        placed.append((a, fruit.z, start - move, start + total, 0.0))
        free[a] = start + total
        heights[a].append(fruit.z)
    for a in plan.jobs:
        plan.jobs[a].sort(key=lambda job: job.start)
    return plan


def upper_bound(fruits: Sequence[Fruit], platform_y: float, speed: float, duration: float, settings: SchedulerSettings, time_limit: float = 10.0) -> int:
    """
    An upper bound on the fruit any schedule could pick from these fruit in the next duration seconds: the same problem with the arms
    free to pass each other and no time to move between fruit, each arm picking one fruit at a time within its reach window and height
    range. Every real schedule is a schedule of this relaxed problem, so it can pick no more. Solved by CP-SAT; if the solver stops
    before proving the optimum, its best bound is returned, which is still an upper bound.
    """
    from ortools.sat.python import cp_model
    up = lambda seconds: int(math.ceil(seconds / TICK - 1e-9))
    down = lambda seconds: int(math.floor(seconds / TICK + 1e-9))
    model = cp_model.CpModel()
    intervals = {a: [] for a in range(settings.arm_count)}
    presences = []
    for i, fruit in enumerate(fruits):
        enter, leave = reach_window(fruit, platform_y, speed, settings.side_travel)
        detach, total = pick_times(fruit, settings)
        earliest, latest = max(enter, 0.0), min(leave - detach, duration - detach)
        if latest < earliest:
            continue
        options = []
        for a in range(settings.arm_count):
            if not can_reach(a, fruit.z, settings):
                continue
            present = model.NewBoolVar(f"f{i}a{a}")
            # Only until the arm is back out of the canopy occupies it in the relaxation; delivery may overlap the next job
            interval = model.NewOptionalFixedSizeIntervalVar(model.NewIntVar(down(earliest), up(latest), f"s{i}a{a}"), down(detach), present, f"i{i}a{a}")
            intervals[a].append(interval)
            options.append(present)
        if options:
            model.AddAtMostOne(options)
            presences += options
    if not presences:
        return 0
    for a in intervals:
        model.AddNoOverlap(intervals[a])
    model.Maximize(sum(presences))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 4
    status = solver.Solve(model)
    if status == cp_model.OPTIMAL:
        return int(round(solver.ObjectiveValue()))
    return int(np.floor(solver.BestObjectiveBound() + 1e-6))
