import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_MDL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.curve_speed import MAX_LAT_ACCEL, CurveSpeed
from openpilot.selfdrive.controls.tests.test_gwm_follow_distance import Mk4Maneuver
from openpilot.selfdrive.modeld.constants import ModelConstants

T_IDXS = np.array(ModelConstants.T_IDXS)
CURVE_START = 400.


def set_path(model, v, curvature):
  model.position.t = T_IDXS.tolist()
  model.position.x = (v * T_IDXS).tolist()
  model.velocity.x = [float(v)] * len(T_IDXS)
  model.orientationRate.z = (v * curvature).tolist()


class CurveManeuver(Mk4Maneuver):
  def __init__(self, v, radius, autospeed=True):
    super().__init__(2, autospeed=autospeed, lead_relevancy=False, duration=25., initial_speed=v, breakpoints=[0.], cruise_values=[v])
    self.radius = radius

  def _make_messages(self, i):
    msgs = super()._make_messages(i)
    v = self.v_ego[i]
    set_path(msgs['modelV2'], v, (self.x_ego[i] + v * T_IDXS >= CURVE_START) / self.radius)
    return msgs


class TestCurveSpeed(OpenpilotTestCase):
  def test_slows_early_gently_and_only_as_needed(self):
    v0 = 110 * CV.KPH_TO_MS
    for radius in (200., -200., 250., 300.):
      with self.subTest(radius=radius):
        t, x, _, v, _, a, _ = CurveManeuver(v0, radius).evaluate()
        start = np.argmax(x >= CURVE_START)
        self.assertGreater(t[start] - t[np.argmax(a < -0.2)], 5.)
        self.assertGreater(a.min(), -1.)
        self.assertLess(np.abs(np.diff(a)).max() / DT_MDL, 1.01)
        np.testing.assert_allclose(v[start:]**2 / abs(radius), MAX_LAT_ACCEL, rtol=0.05)

  def test_keeps_the_speed_when_it_is_already_comfortable(self):
    v0 = 100 * CV.KPH_TO_MS
    v = CurveManeuver(v0, v0**2 / 2.2).evaluate()[3]
    self.assertGreater(v.min(), v0 - 0.2)

  def test_only_with_autospeed(self):
    v0 = 110 * CV.KPH_TO_MS
    v = CurveManeuver(v0, 200., autospeed=False).evaluate()[3]
    self.assertGreater(v.min(), v0 - 0.2)

  def test_a_banked_road_allows_more_speed(self):
    accel = {}
    for roll in (-0.05, 0., 0.05):
      model = log.ModelDataV2()
      set_path(model, 25., np.full(len(T_IDXS), 1 / 230.))
      curve_speed = CurveSpeed(DT_MDL)
      for _ in range(100):
        accel[roll] = curve_speed.update(model, roll, 25., 0.)
    self.assertLess(accel[-0.05], accel[0.])
    self.assertLess(accel[0.], 0.)
    self.assertGreater(accel[0.05], 0.)

  def test_no_limit_without_a_path(self):
    self.assertEqual(CurveSpeed(DT_MDL).update(log.ModelDataV2(), 0., 25., 0.), ACCEL_MAX)
