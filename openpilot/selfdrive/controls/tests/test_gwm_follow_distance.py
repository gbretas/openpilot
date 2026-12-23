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
  def __init__(self, bars, **kwargs):
    super().__init__('', lead_relevancy=True, **kwargs)
    self.bars = bars

  def _make_messages(self, i):
    return super()._make_messages(i) | {'gwmState': custom.GwmState(followDistance=self.bars)}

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
