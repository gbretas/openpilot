from types import SimpleNamespace
from unittest import mock

import numpy as np

from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_MDL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.accel_boost import AccelBoost
from openpilot.selfdrive.controls.tests.test_curve_speed import T_IDXS, CurveManeuver, set_path
from openpilot.selfdrive.controls.tests.test_gwm_follow_distance import Mk4Maneuver
from openpilot.selfdrive.controls.tests.test_lead_exit import LeadExitManeuver
from openpilot.selfdrive.test.longitudinal_maneuvers.maneuver import Maneuver

Personality = log.LongitudinalPersonality
A_MAX = 2.  # m/s^2, the panda's limit too
RISE = 0.5  # m/s^3, how fast the aggressive boost comes in
MAX_EXTRA = 0.25  # m/s^2, the most it adds to what aggressive was before
PLAN_AHEAD = 3.  # m/s, a clear road


class BoostBefore:
  """The boost as it was before aggressive got stronger, numbers written out"""
  def __init__(self, dt=DT_MDL):
    self.plan_alpha = dt / (0.3 + dt)
    self.bias_alpha = dt / (1.0 + dt)
    self.reset()

  def reset(self):
    self.plan_ahead = None
    self.bias = 0.0

  def update(self, sm, a, curve_offset):
    personality = sm['selfdriveState'].personality
    bias, gain = (0.3, 0.2) if personality == Personality.aggressive else (0.15, 0.1) if personality == Personality.standard else (0.0, 0.0)
    pos = sm['modelV2'].position
    plan_ahead = pos.x[-1] / pos.t[-1] - max(sm['carState'].vEgo, 1.0) if len(pos.x) else -0.5
    self.plan_ahead = plan_ahead if self.plan_ahead is None else (1. - self.plan_alpha) * self.plan_ahead + self.plan_alpha * plan_ahead
    gate = np.interp(self.plan_ahead, [-0.5, 1.0], [0.0, 1.0]) if curve_offset == 0.0 else 0.0
    self.bias = (1. - self.bias_alpha) * min(self.bias, bias * gate) + self.bias_alpha * (bias * gate)
    return a + gate * gain * max(a, 0.0) + self.bias


def get_sm(personality, plan_ahead=PLAN_AHEAD, v_ego=15.):
  x = [] if plan_ahead is None else [0., (v_ego + plan_ahead) * 10.]
  return {'selfdriveState': SimpleNamespace(personality=personality), 'carState': SimpleNamespace(vEgo=v_ego),
          'modelV2': SimpleNamespace(position=SimpleNamespace(x=x, t=[0., 10.][:len(x)]))}


def drive(boost, personality, accel, plan_ahead=PLAN_AHEAD, curve_offset=0., seconds=5.):
  """The boost alone, with everything held"""
  return np.array([boost.update(get_sm(personality, plan_ahead), accel, curve_offset) - accel for _ in range(round(seconds / DT_MDL))])


def drive_random(boosts, personality, steps=20000, seed=0):
  """What the model asked for and what each boost made of it, with the plan and the curves coming and going"""
  rng = np.random.default_rng(seed)

  def hold(low, high, n):
    return np.repeat(rng.uniform(low, high, steps // n + 1), n)[:steps]

  accel = np.clip(hold(-3., 2.5, 30) + rng.normal(0., 0.1, steps), -3., 2.5)
  plan_ahead = hold(-3., 5., 50) + rng.normal(0., 0.3, steps)
  v_ego = hold(0., 35., 200)
  curve_offset = np.minimum(hold(-0.3, 1., 40), 0.)
  no_path, reset = rng.random((2, steps)) < 0.003
  output = np.zeros((len(boosts), steps))
  for i in range(steps):
    sm = get_sm(personality, None if no_path[i] else plan_ahead[i], v_ego[i])
    for j, boost in enumerate(boosts):
      if reset[i]:
        boost.reset()
      output[j, i] = boost.update(sm, accel[i], curve_offset[i])
  return accel, output


class EagerModel(Maneuver):
  """The model asks for `model_accel` all along, with a plan that runs ahead"""
  model_accel = 1.5

  def _make_messages(self, i):
    msgs = super()._make_messages(i)
    model = msgs['modelV2']
    if not len(model.position.x):
      set_path(model, self.v_ego[i], np.zeros(len(T_IDXS)))
    model.position.x = (np.array(model.position.x) + PLAN_AHEAD * T_IDXS).tolist()
    model.action.desiredAcceleration = float(np.broadcast_to(self.model_accel, self.t.shape)[i])
    return msgs

  def _step(self, i):
    super()._step(i)
    self.limits = [*getattr(self, 'limits', []), (self.planner.lead_exit.accel, self.planner.curve_speed.accel)]


class OpenRoad(EagerModel, Mk4Maneuver):
  def __init__(self, personality, model_accel, autospeed=True, duration=8., v_cruise=50.):
    super().__init__(2, autospeed=autospeed, lead_relevancy=False, duration=duration, initial_speed=5., breakpoints=[0.], cruise_values=[v_cruise],
                     personality=personality)
    self.model_accel = model_accel


class EagerLeadExit(EagerModel, LeadExitManeuver):
  pass


class EagerCurve(EagerModel, CurveManeuver):
  pass


class TestOtherPersonalities(OpenpilotTestCase):
  def test_same_boost_as_before(self):
    for personality in (Personality.standard, Personality.relaxed):
      for seed in range(3):
        with self.subTest(personality=personality, seed=seed):
          _, (after, before) = drive_random((AccelBoost(DT_MDL), BoostBefore(DT_MDL)), personality, seed=seed)
          np.testing.assert_array_equal(after, before)

  def test_same_speed_as_before(self):
    # m/s after 1, 5, 8 and 15 s of gas, brake and gas again
    set_speed_only = (5.732647, 13.611966, 19.611966, 25.025089)
    for personality, autospeed, before in ((Personality.standard, True, (5.732647, 11.557254, 11.444049, 16.491364)),
                                           (Personality.relaxed, True, (5.714272, 10.514272, 9.906772, 13.529272)),
                                           (Personality.standard, False, set_speed_only),
                                           (Personality.relaxed, False, set_speed_only)):
      with self.subTest(personality=personality, autospeed=autospeed):
        road = OpenRoad(personality, None, autospeed=autospeed, duration=15., v_cruise=25.)
        road.model_accel = np.interp(road.t, [5., 6., 8., 9.], [1.2, -0.5, -0.5, 0.6])
        v = road.evaluate()[3]
        np.testing.assert_allclose(v[[20, 100, 160, 300]], before, rtol=0., atol=1e-5)


class TestAggressive(OpenpilotTestCase):
  def test_a_little_stronger_than_before_on_an_open_road(self):
    for model_accel in (0.4, 0.8, 1.2):
      with self.subTest(model_accel=model_accel):
        after = OpenRoad(Personality.aggressive, model_accel).evaluate()[5][-1]
        with mock.patch('openpilot.selfdrive.controls.lib.longitudinal_planner.AccelBoost', BoostBefore):
          before = OpenRoad(Personality.aggressive, model_accel).evaluate()[5][-1]
        self.assertAlmostEqual(after, before + 0.2 * model_accel, places=2)

  def test_never_much_stronger_than_before(self):
    _, output = drive_random((AccelBoost(DT_MDL), BoostBefore(DT_MDL)), Personality.aggressive)
    after, before = np.minimum(output, A_MAX)
    self.assertLess((after - before).max(), MAX_EXTRA)

  def test_never_over_the_limit(self):
    for autospeed in (True, False):
      for model_accel in (A_MAX, 5., 100.):
        with self.subTest(autospeed=autospeed, model_accel=model_accel):
          self.assertEqual(OpenRoad(Personality.aggressive, model_accel, autospeed=autospeed).evaluate()[5].max(), A_MAX)

  def test_comes_in_gently(self):
    for dt in (DT_MDL, DT_MDL / 5):
      with self.subTest(dt=dt):
        accel, (output,) = drive_random((AccelBoost(dt),), Personality.aggressive)
        self.assertAlmostEqual(np.diff(output - accel, prepend=0.).max(), RISE * dt)

  def test_starts_over_when_disengaged(self):
    boost = AccelBoost(DT_MDL)
    drive(boost, Personality.aggressive, 1.)
    boost.reset()
    self.assertLess(drive(boost, Personality.aggressive, 1.)[0], RISE * DT_MDL + 1e-9)

  def test_drops_at_once_for_a_curve(self):
    boost = AccelBoost(DT_MDL)
    self.assertGreater(drive(boost, Personality.aggressive, 1.)[-1], 0.4)
    self.assertEqual(drive(boost, Personality.aggressive, 1., curve_offset=-0.01)[0], 0.)

  def test_drops_with_the_plan_as_fast_as_before(self):
    left = []
    for boost in (AccelBoost(DT_MDL), BoostBefore(DT_MDL)):
      full = drive(boost, Personality.aggressive, 1., seconds=20.)[-1]
      left.append(drive(boost, Personality.aggressive, 1., plan_ahead=-3., seconds=1.) / full)
    np.testing.assert_allclose(*left, atol=1e-6)
    self.assertEqual(left[0][round(0.5 / DT_MDL)], 0.)

  def test_brakes_exactly_as_before(self):
    for seed in range(3):
      with self.subTest(seed=seed):
        accel, (after, before) = drive_random((AccelBoost(DT_MDL), BoostBefore(DT_MDL)), Personality.aggressive, seed=seed)
        braking = accel <= 0.
        self.assertGreater(braking.sum(), 1000)
        np.testing.assert_array_equal(after[braking], before[braking])

  def test_brakes_as_the_model_when_the_plan_slows(self):
    boost = AccelBoost(DT_MDL)
    drive(boost, Personality.aggressive, 1.)
    self.assertEqual(drive(boost, Personality.aggressive, -1.5, plan_ahead=-3., seconds=1.)[-1], 0.)

  def test_waits_for_the_car_ahead_to_leave(self):
    maneuver = EagerLeadExit(Personality.aggressive)
    maneuver.gwm_state.autospeed = True
    a, _ = maneuver.after()
    self.assertLess(a[:round(1. / DT_MDL)].max(), 0.2)
    self.assertLessEqual((a[1:] - np.array(maneuver.limits)[-len(a) + 1:, 0]).max(), 0.)
    self.assertGreater(a.max(), 1.5)

  def test_slows_for_a_curve(self):
    maneuver = EagerCurve(90 * CV.KPH_TO_MS, 160.)
    self.assertEqual(maneuver.personality, Personality.aggressive)
    a = maneuver.evaluate()[5]
    self.assertLessEqual((a[1:] - np.array(maneuver.limits)[:, 1]).max(), 0.)
    self.assertLess(a.min(), -0.5)

  def test_no_jump_when_switching_to_it(self):
    for personality in (Personality.standard, Personality.relaxed):
      with self.subTest(personality=personality):
        boost = AccelBoost(DT_MDL)
        drive(boost, Personality.aggressive, 1.)  # it was on before
        held = drive(boost, personality, 1.)[-1]
        after = drive(boost, Personality.aggressive, 1.)
        steps = np.diff(after, prepend=held)
        self.assertLess(steps.max(), RISE * DT_MDL + 1e-9)
        self.assertGreater(steps.min(), -1e-9)  # nor does it let off first
        self.assertGreater(after[-1], held)
