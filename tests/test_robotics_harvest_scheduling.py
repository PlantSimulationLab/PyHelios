"""
Tests for the multi-level harvester's scheduler (pyhelios.robotlearning.tasks.harvest_scheduling): pure Python on OR-Tools' CP-SAT,
with no native library.
"""

import dataclasses

import numpy as np
import pytest

pytest.importorskip("ortools")

from pyhelios.robotlearning.tasks.harvest_scheduling import (SchedulerSettings, Fruit, ArmState, Plan, schedule, greedy_schedule, upper_bound,
                                                             reach_window, pick_times, travel_seconds, heights_compatible, can_reach)

pytestmark = pytest.mark.cross_platform


def settings(**changes):
    values = dict(side_travel=0.3, level_gap=0.25, level_ranges=[(0.3, 1.4), (0.55, 1.65), (0.8, 1.9)], max_speed=0.4, plane_x=-0.7,
                  pull_seconds=2.5, time_limit=2.0)
    values.update(changes)
    return SchedulerSettings(**values)


def check_plan(plan: Plan, fruits, arms, platform_y, speed, s: SchedulerSettings):
    """
    Every condition a plan must meet, checked independently of the solver. A job holds its fruit's height from when its arm sets off for
    it (Job.depart; as soon as the arm's previous job ends if the plan does not say) until it is done, and a pick under way holds its
    height until it is done; no two arms may hold heights that break the levels' gaps at the same time.
    """
    by_id = {f.id: f for f in fruits}
    seen = set()
    holds = []  # (arm, height, from, until, whether it is a pick under way)
    for a, jobs in plan.jobs.items():
        previous_end, previous_height = arms[a].free_in, arms[a].height
        for job in jobs:
            fruit = by_id[job.fruit]
            assert job.fruit not in seen, "a fruit given to two arms"
            seen.add(job.fruit)
            assert can_reach(a, fruit.z, s), f"arm {a} cannot reach height {fruit.z}"
            enter, leave = reach_window(fruit, platform_y, speed, s.side_travel)
            detach, total = pick_times(fruit, s)
            assert job.start >= max(enter, 0.0) - 1e-6, "started before the fruit was in reach"
            assert job.start + detach <= leave + 1e-6, "the fruit's place leaves reach before the arm is back out of the canopy"
            assert job.end >= job.start + total - 1e-6 and job.end <= job.start + total + 0.051
            depart = getattr(job, "depart", previous_end)
            assert depart >= previous_end - 1e-6, "an arm sets off for a job before its previous job (or the pick under way) is done"
            assert job.start >= depart + travel_seconds(previous_height, fruit.z, s) - 1e-6, "no time to move to the job's height and place"
            holds.append((a, fruit.z, depart, job.end, False))
            previous_end, previous_height = job.end, fruit.z
    for a, arm in enumerate(arms):
        if arm.busy_with is not None:
            assert arm.busy_with not in seen, "a fruit an arm is already picking was planned again"
            holds.append((a, arm.height, 0.0, arm.free_in, True))
    # An arm's height now may sit a little inside the gap (the levels' stops are not rigid): allow it a centimetre
    loose = dataclasses.replace(s, level_gap=s.level_gap - 0.01)
    for n, (a, ha, fa, ua, now_a) in enumerate(holds):
        for b, hb, fb, ub, now_b in holds[n + 1:]:
            if a != b and fa < ub - 1e-6 and fb < ua - 1e-6:
                assert heights_compatible(a, ha, b, hb, loose if now_a or now_b else s), \
                    f"arm {a} holds {ha:.2f} m over {fa:.2f}-{ua:.2f} s while arm {b} holds {hb:.2f} m over {fb:.2f}-{ub:.2f} s"


def random_row(rng, count, length=4.0):
    return [Fruit(k, float(rng.uniform(-0.6, -0.2)), float(rng.uniform(0.0, length)), float(rng.uniform(0.3, 1.9))) for k in range(count)]


class TestBuildingBlocks:

    def test_window_and_times(self):
        s = settings()
        enter, leave = reach_window(Fruit(0, -0.3, 1.0, 1.0), 0.0, 0.1, 0.3)
        assert (enter, leave) == pytest.approx((7.0, 13.0))
        detach, total = pick_times(Fruit(0, -0.3, 1.0, 1.0), s)
        assert detach == pytest.approx(0.4 / 0.4 + 0.5 + 2.5 + 0.4 / 0.4)  # extend, seal, pull, retract
        assert total == pytest.approx(detach + 0.4)
        assert travel_seconds(0.5, 1.3, s) == pytest.approx(2.0)
        assert travel_seconds(1.0, 1.0, s) == pytest.approx(s.line_up_seconds)

    def test_heights_compatible(self):
        s = settings()
        assert heights_compatible(0, 0.5, 1, 0.75, s)
        assert not heights_compatible(0, 0.5, 1, 0.7, s)
        assert not heights_compatible(1, 0.5, 0, 0.9, s)  # the upper arm below the lower one
        assert heights_compatible(0, 0.5, 2, 1.0, s) and not heights_compatible(0, 0.5, 2, 0.95, s)
        assert not heights_compatible(1, 1.0, 1, 1.5, s)

    def test_settings_are_checked(self):
        with pytest.raises(ValueError):
            settings(side_travel=0.0)
        with pytest.raises(ValueError):
            settings(pull_seconds=-1.0)


class TestSchedule:

    def test_one_arm_picks_two_fruit_in_turn(self):
        s = settings(level_ranges=[(0.3, 1.9)])
        fruits = [Fruit(0, -0.3, 0.2, 1.0), Fruit(1, -0.3, 0.25, 1.2)]
        arms = [ArmState(1.0)]
        plan = schedule(fruits, arms, 0.0, 0.02, s)  # 30 s of reach: time for both
        check_plan(plan, fruits, arms, 0.0, 0.02, s)
        assert plan.picked == 2 and plan.status == "optimal"

    def test_a_fruit_that_leaves_reach_too_soon_is_not_planned(self):
        s = settings()
        fruits = [Fruit(0, -0.3, -0.25, 1.0)]  # leaves reach in 0.05 m / 0.1 m/s = 0.5 s, less than the 4 s to detach it
        plan = schedule(fruits, [ArmState(1.0), ArmState(1.3), ArmState(1.6)], 0.0, 0.1, s)
        assert plan.picked == 0

    def test_each_fruit_goes_to_an_arm_that_reaches_its_height(self):
        s = settings()
        fruits = [Fruit(0, -0.3, 0.1, 0.35), Fruit(1, -0.3, 0.1, 1.85)]  # only the bottom arm reaches 0.35 m, only the top 1.85 m
        arms = [ArmState(0.5), ArmState(1.0), ArmState(1.5)]
        plan = schedule(fruits, arms, 0.0, 0.05, s)
        check_plan(plan, fruits, arms, 0.0, 0.05, s)
        assert [j.fruit for j in plan.jobs[0]] == [0] and [j.fruit for j in plan.jobs[2]] == [1]

    def test_arms_at_conflicting_heights_take_turns(self):
        """Two fruit 0.1 m apart in height: two arms cannot work on them at once, so the picks happen one after the other"""
        s = settings()
        fruits = [Fruit(0, -0.3, 0.0, 1.0), Fruit(1, -0.3, 0.05, 1.1)]
        arms = [ArmState(0.9), ArmState(1.15), ArmState(1.6)]
        plan = schedule(fruits, arms, 0.0, 0.02, s)
        check_plan(plan, fruits, arms, 0.0, 0.02, s)
        assert plan.picked == 2
        jobs = sorted((j for js in plan.jobs.values() for j in js), key=lambda j: j.start)
        if jobs[0].arm != jobs[1].arm:
            assert jobs[1].start >= jobs[0].end - 1e-6

    def test_a_busy_arm_keeps_its_pick_and_blocks_conflicting_heights(self):
        s = settings()
        fruits = [Fruit(0, -0.3, 0.0, 1.0), Fruit(1, -0.3, 0.1, 1.05)]
        arms = [ArmState(1.0, free_in=3.0, busy_with=0), ArmState(1.2), ArmState(1.6)]
        plan = schedule(fruits, arms, 0.0, 0.02, s)
        check_plan(plan, fruits, arms, 0.0, 0.02, s)
        assert all(j.fruit != 0 for js in plan.jobs.values() for j in js)
        assert plan.picked == 1

    def test_the_previous_plan_is_kept_when_it_costs_nothing(self):
        s = settings()
        fruits = [Fruit(0, -0.3, 0.0, 1.0)]  # the middle arm can take it, and so can the bottom one
        arms = [ArmState(1.0), ArmState(1.25), ArmState(1.6)]
        for arm in (0, 1):
            plan = schedule(fruits, arms, 0.0, 0.02, s, previous={0: arm})
            assert plan.next_job(arm) is not None and plan.next_job(arm).fruit == 0

    @pytest.mark.parametrize("speed", [0.02, 0.05, 0.1])
    def test_random_rows_meet_every_condition_and_beat_greedy_within_the_bound(self, speed):
        s = settings()
        rng = np.random.default_rng(int(speed * 1000))
        for trial in range(3):
            fruits = random_row(rng, 30)
            arms = [ArmState(0.6), ArmState(1.1), ArmState(1.6)]
            plan = schedule(fruits, arms, 0.0, speed, s, horizon=200.0)
            greedy = greedy_schedule(fruits, arms, 0.0, speed, s, horizon=200.0)
            check_plan(plan, fruits, arms, 0.0, speed, s)
            check_plan(greedy, fruits, arms, 0.0, speed, s)
            bound = upper_bound(fruits, 0.0, speed, 200.0, s)
            assert greedy.picked <= plan.picked <= bound, (greedy.picked, plan.picked, bound)

    def test_finishing_others_sooner_never_outweighs_a_fruit(self):
        """One arm and 13 fruit that all fit in their windows: whichever is picked last ends about 80 s out, which must not make the solver drop it"""
        s = settings(level_ranges=[(0.3, 1.9)], time_limit=5.0)
        fruits = [Fruit(k, -0.3, 0.29, 1.0) for k in range(13)]  # each in reach for about 118 s at 0.005 m/s
        plan = schedule(fruits, [ArmState(1.0)], 0.0, 0.005, s, horizon=200.0)
        assert plan.picked == 13
        assert plan.status in ("optimal", "feasible"), plan.status  # found by the solver, not rescued by the greedy fallback

    def test_an_arm_waiting_for_a_later_fruit_sets_off_only_once_its_neighbor_is_out_of_the_way(self):
        """
        The middle arm's only fruit (at 1.5 m, which the bottom arm cannot reach) comes into reach in 25 s; the bottom arm has a fruit at
        1.3 m now, which needs the middle arm at 1.55 m or above. Setting off for its fruit at once, the middle arm would sit at 1.5 m on top
        of the bottom arm's pick. The plan must have it set off only once the bottom arm is done, and still pick both.
        """
        s = settings(level_ranges=[(0.3, 1.4), (0.55, 1.65)])
        fruits = [Fruit(0, -0.3, 0.0, 1.3), Fruit(1, -0.3, 0.8, 1.5)]
        arms = [ArmState(0.6), ArmState(1.6)]
        for plan in (schedule(fruits, arms, 0.0, 0.02, s, horizon=60.0), greedy_schedule(fruits, arms, 0.0, 0.02, s, horizon=60.0)):
            check_plan(plan, fruits, arms, 0.0, 0.02, s)
            assert plan.picked == 2, plan

    def test_an_arm_already_on_its_way_is_not_sent_back_to_wait(self):
        """
        The middle arm has set off for a fruit that comes into reach in 25 s: kept, it holds the fruit's height from now, rather than the
        plan having it set off again later (greedy would otherwise leave as late as it can); the bottom arm's fruit, low enough to work
        under it, is picked meanwhile
        """
        s = settings(level_ranges=[(0.3, 1.4), (0.55, 1.65)])
        fruits = [Fruit(0, -0.3, 0.0, 0.9), Fruit(1, -0.3, 0.8, 1.5)]
        for heading, kept_from_now in ((None, False), (1, True)):
            arms = [ArmState(0.6), ArmState(1.55, heading_for=heading)]
            for plan in (schedule(fruits, arms, 0.0, 0.02, s, horizon=60.0), greedy_schedule(fruits, arms, 0.0, 0.02, s, horizon=60.0)):
                check_plan(plan, fruits, arms, 0.0, 0.02, s)
                assert plan.picked == 2, plan
                if kept_from_now:
                    assert plan.next_job(1).depart == 0.0, plan
            if heading is None:
                assert plan.next_job(1).depart > 0.0, plan  # greedy, with no arm under way, sets off as late as it can

    def test_an_option_that_rounding_leaves_no_room_for_does_not_sink_the_whole_solve(self):
        """
        An arm free in 0.01 s whose move to fruit 0 takes 0.76 s: its earliest start rounds up to tick 16 (0.77 s), the same tick as its
        latest (0.82 s, rounded down). Setting off and moving rounded up separately (ticks 1 + 16) cannot fit there, which must only rule
        that option out, not make the model infeasible, so that the solver still plans fruit 1 rather than falling back to greedy.
        """
        s = settings(level_ranges=[(0.3, 1.9)])
        fruits = [Fruit(0, -0.3, 0.282, 1.304), Fruit(1, -0.3, 2.0, 1.0)]
        arms = [ArmState(1.0, free_in=0.01)]
        plan = schedule(fruits, arms, 0.0, 0.1, s, horizon=60.0)
        check_plan(plan, fruits, arms, 0.0, 0.1, s)
        assert plan.picked == 1 and plan.status in ("optimal", "feasible"), plan

    def test_no_fruit(self):
        plan = schedule([], [ArmState(0.5), ArmState(1.0), ArmState(1.5)], 0.0, 0.05, settings())
        assert plan.picked == 0 and plan.next_job(0) is None

    def test_arguments_are_checked(self):
        with pytest.raises(ValueError):
            schedule([], [ArmState(0.5)], 0.0, 0.05, settings())
        with pytest.raises(ValueError):
            schedule([], [ArmState(0.5), ArmState(1.0), ArmState(1.5)], 0.0, 0.0, settings())
