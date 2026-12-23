from unittest import mock

import numpy as np

from opendbc.car import gen_empty_fingerprint
from opendbc.car.car_helpers import interfaces
from opendbc.car.gwm.values import CAR as GWM
from openpilot.cereal import custom, log
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.longitudinal_mpc_lib.long_mpc import STOP_DISTANCE
from openpilot.selfdrive.controls.lib.longitudinal_planner import GWM_MK4_T_FOLLOW, LongitudinalPlanner
from openpilot.selfdrive.test.longitudinal_maneuvers import maneuver

Personality = log.LongitudinalPersonality


class Mk4Maneuver(maneuver.Maneuver):
  def __init__(self, bars, autospeed=None, red_light=False, lead_relevancy=True, **kwargs):
    super().__init__('', lead_relevancy=lead_relevancy, **kwargs)
    self.gwm_state = custom.GwmState(followDistance=bars)
    if autospeed is not None:
      self.gwm_state.autospeed = autospeed
    self.red_light = red_light

  def _make_messages(self, i):
    msgs = super()._make_messages(i) | {'gwmState': self.gwm_state}
    if self.red_light:
      msgs['modelV2'].action.desiredAcceleration = -1.5
      msgs['modelV2'].action.shouldStop = bool(self.v_ego[i] < 0.5)
    return msgs

  def evaluate(self):
    CP = interfaces[GWM.GWM_HAVAL_H6_MK4].get_params(GWM.GWM_HAVAL_H6_MK4, gen_empty_fingerprint(), [], True, False, False)
    with mock.patch.object(maneuver, "LongitudinalPlanner", lambda _, init_v: LongitudinalPlanner(CP, init_v=init_v)):
      valid, output = super().evaluate()
    assert valid
    return output.T


class TestGwmFollowDistance(OpenpilotTestCase):
  def test_each_bar_is_its_own_distance_with_any_personality(self):
    v = 15.
    for personality in (Personality.aggressive, Personality.standard, Personality.relaxed):
      for bars, t_follow in enumerate(GWM_MK4_T_FOLLOW, 1):
        with self.subTest(personality=personality, bars=bars):
          d_rel = Mk4Maneuver(bars, duration=60., initial_speed=v, initial_distance_lead=60., speed_lead_values=[v], breakpoints=[0.],
                              personality=personality).evaluate()[6]
          self.assertAlmostEqual((d_rel[-1] - STOP_DISTANCE) / v, t_follow, delta=0.1)

  def test_the_personality_is_only_the_reaction(self):
    # the lead pulls away: same distance, relaxed is the smoothest and aggressive the quickest
    peak_jerk = {}
    for personality in (Personality.aggressive, Personality.standard, Personality.relaxed):
      a_ego = Mk4Maneuver(1, duration=20., initial_speed=10., initial_distance_lead=17.5, speed_lead_values=[10., 10., 15.], breakpoints=[0., 5., 8.],
                          personality=personality).evaluate()[5]
      peak_jerk[personality] = np.diff(a_ego[20:]).max()
    self.assertLess(peak_jerk[Personality.relaxed], peak_jerk[Personality.standard])
    self.assertLess(peak_jerk[Personality.standard], peak_jerk[Personality.aggressive])


class TestGwmAutospeed(OpenpilotTestCase):
  def _v_end(self, **kwargs):
    return Mk4Maneuver(2, duration=30., initial_speed=15., initial_distance_lead=100., breakpoints=[0.], cruise_values=[15.], **kwargs).evaluate()[3][-1]

  def test_only_autospeed_stops_at_a_red_light(self):
    # on until told otherwise
    for autospeed, v_end in ((None, 0.), (True, 0.), (False, 15.)):
      with self.subTest(autospeed=autospeed):
        self.assertAlmostEqual(self._v_end(autospeed=autospeed, red_light=True, lead_relevancy=False, speed_lead_values=[0.]), v_end, delta=0.2)

  def test_the_car_ahead_stops_it_either_way(self):
    for autospeed in (True, False):
      with self.subTest(autospeed=autospeed):
        self.assertAlmostEqual(self._v_end(autospeed=autospeed, speed_lead_values=[0.]), 0., delta=0.1)
