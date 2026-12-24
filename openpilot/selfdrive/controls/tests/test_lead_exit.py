from types import SimpleNamespace
from unittest import mock

import numpy as np

from opendbc.car.interfaces import ACCEL_MAX, ACCEL_MIN
from openpilot.cereal import log
from openpilot.common.realtime import DT_MDL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.lead_exit import LeadExit
from openpilot.selfdrive.controls.tests.test_gwm_follow_distance import Mk4Maneuver

Personality = log.LongitudinalPersonality
PERSONALITIES = (Personality.aggressive, Personality.standard, Personality.relaxed)
WAIT_TIME = {Personality.aggressive: 1., Personality.standard: 1.5, Personality.relaxed: 2.5}  # s
JERK = {Personality.aggressive: 1.5, Personality.standard: 1., Personality.relaxed: 0.6}  # m/s^3
V = 15.
GONE = 10.  # s


class LeadExitManeuver(Mk4Maneuver):
  """Behind a slower car, until the camera slides to another one `farther` ahead, or sees none, for `gone_time`"""
  def __init__(self, personality, gone_time=100., farther=None, blinker=None, lane_change=False, disengaged_time=0., v_lead=(V, V, V), v_ego=V, d_rel=28.):
    super().__init__(2, autospeed=False, duration=GONE + 6., initial_speed=v_ego, initial_distance_lead=d_rel, speed_lead_values=v_lead,
                     breakpoints=[0., GONE, GONE + 4.], cruise_values=[V + 10.] * 3, personality=personality)
    self.gone = (self.t >= GONE) & (self.t < GONE + gone_time)
    if farther is None:
      self.prob_lead[self.gone] = 0.
      self.lead_present &= ~self.gone
    self.farther = farther
    self.blinker = blinker
    self.lane_change = lane_change
    self.disengaged = (self.t >= GONE) & (self.t < GONE + disengaged_time)
    self.should_stop = []

  def _make_messages(self, i):
    self.enabled = not self.disengaged[i]
    msgs = super()._make_messages(i)
    if self.gone[i]:
      if self.farther is not None:
        slide = float(min((self.t[i] - GONE) / 0.5, 1.) * self.farther)
        msgs['radarState'].leadOne.dRel += slide
        msgs['radarState'].leadTwo.dRel += slide
      if self.blinker is not None:
        setattr(msgs['carState'], self.blinker, True)
      if self.lane_change:
        msgs['modelV2'].meta.laneChangeState = log.LaneChangeState.laneChangeStarting
    return msgs

  def _step(self, i):
    super()._step(i)
    self.should_stop.append(self.planner.output_should_stop)

  def after(self):
    """What it did once the car was gone: accel and distance"""
    output = self.evaluate()[:, round(GONE / DT_MDL):]
    return output[5], output[6]


class TestLeadExit(OpenpilotTestCase):
  def test_waits_then_speeds_up_gently_by_personality(self):
    for farther in (None, 60.):
      for personality in PERSONALITIES:
        with self.subTest(farther=farther, personality=personality):
          a, _ = LeadExitManeuver(personality, farther=farther).after()
          self.assertLess(a[:round(WAIT_TIME[personality] / DT_MDL)].max(), 0.2)
          self.assertLess(np.diff(a).max() / DT_MDL, JERK[personality] + 0.01)
          self.assertGreater(a.min(), -0.1)
          self.assertGreater(a.max(), 1.)
          self.assertLess(np.argmax(a > 1.) * DT_MDL, WAIT_TIME[personality] + 1. / JERK[personality] + 0.25)

  def _before(self, *args, **kwargs):
    with mock.patch.object(LeadExit, 'update', return_value=ACCEL_MAX):
      return LeadExitManeuver(*args, **kwargs).after()

  def test_a_car_that_comes_back_is_still_followed(self):
    for personality in PERSONALITIES:
      for farther in (None, 60.):
        with self.subTest(personality=personality, farther=farther):
          kwargs = {'gone_time': WAIT_TIME[personality] / 2, 'farther': farther}
          a, d_rel = LeadExitManeuver(personality, **kwargs).after()
          self.assertLess(a.max(), 0.5)
          self.assertLess(a.max(), self._before(personality, **kwargs)[0].max() / 2)
          self.assertGreater(a.min(), -0.2)
          self.assertGreater(d_rel.min(), d_rel[0] - 2.)

  def test_speeds_up_less_and_brakes_softer_when_the_car_comes_back_braking(self):
    for personality in PERSONALITIES:
      with self.subTest(personality=personality):
        kwargs = {'gone_time': 2., 'v_lead': (V, V, V - 8.)}
        a, d_rel = LeadExitManeuver(personality, **kwargs).after()
        a_before, d_rel_before = self._before(personality, **kwargs)
        self.assertLess(a.max(), a_before.max() - 0.5)
        self.assertGreater(a.min(), a_before.min() + 0.2)
        self.assertGreater(d_rel.min(), d_rel_before.min())

  def test_holds_the_brake_while_it_waits_stopped(self):
    # no brake and no gas would let the car roll
    for personality in PERSONALITIES:
      with self.subTest(personality=personality):
        maneuver = LeadExitManeuver(personality, v_lead=(0., 0., 0.), v_ego=0., d_rel=5.)
        a, _ = maneuver.after()
        moves = np.argmax(a > 0.)
        self.assertGreaterEqual(moves * DT_MDL, WAIT_TIME[personality])
        self.assertTrue(all(maneuver.should_stop[-len(a):][:moves - 1]))
        self.assertGreater(a.max(), 1.)

  def test_free_when_changing_lanes(self):
    for kwargs in ({'blinker': 'leftBlinker'}, {'blinker': 'rightBlinker'}, {'lane_change': True}):
      with self.subTest(**kwargs):
        a, _ = LeadExitManeuver(Personality.relaxed, **kwargs).after()
        self.assertGreater(a[round(1.5 / DT_MDL)], 1.)

  def test_starts_over_when_disengaged(self):
    a, _ = LeadExitManeuver(Personality.relaxed, disengaged_time=0.5).after()
    self.assertGreater(a[round(2.2 / DT_MDL)], 1.)

  def test_a_car_that_speeds_up_is_followed_without_waiting(self):
    kwargs = {'gone_time': 0., 'v_lead': (V, V, V + 8.)}
    np.testing.assert_array_equal(LeadExitManeuver(Personality.relaxed, **kwargs).after(), self._before(Personality.relaxed, **kwargs))


class TestLeadExitLimit(OpenpilotTestCase):
  def _follow(self, lead_exit, seconds, d_rel=20., a_prev=0., personality=Personality.standard, present=True):
    lead = SimpleNamespace(present=present, dRel=d_rel)
    return [lead_exit.update(lead, a_prev, personality) for _ in range(round(seconds / DT_MDL))]

  def test_never_brakes(self):
    lead_exit = LeadExit(DT_MDL)
    self._follow(lead_exit, 3.)
    self.assertEqual(min(self._follow(lead_exit, 5., a_prev=ACCEL_MIN, present=False)), 0.)

  def test_keeps_speeding_up_as_it_was(self):
    lead_exit = LeadExit(DT_MDL)
    self._follow(lead_exit, 3.)
    self.assertEqual(self._follow(lead_exit, 1., a_prev=0.8, present=False), [0.8] * 20)

  def test_not_for_a_car_seen_for_a_moment(self):
    # one of the next lane, in a curve
    lead_exit = LeadExit(DT_MDL)
    self._follow(lead_exit, 0.9)
    self.assertEqual(min(self._follow(lead_exit, 3., present=False)), ACCEL_MAX)

  def test_not_for_a_car_that_cuts_in(self):
    lead_exit = LeadExit(DT_MDL)
    self._follow(lead_exit, 3., d_rel=40.)
    self.assertEqual(min(self._follow(lead_exit, 3., d_rel=10.)), ACCEL_MAX)

  def test_follows_the_farther_car_after_the_wait(self):
    lead_exit = LeadExit(DT_MDL)
    self._follow(lead_exit, 3.)
    self._follow(lead_exit, 10., d_rel=60.)
    self.assertEqual(lead_exit.accel, ACCEL_MAX)
    self.assertAlmostEqual(lead_exit.d_rel, 60., delta=0.1)
    self._follow(lead_exit, DT_MDL, present=False)
    self.assertEqual(lead_exit.accel, 0.)
