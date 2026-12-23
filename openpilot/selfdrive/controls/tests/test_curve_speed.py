import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_MDL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.curve_speed import MAX_LAT_ACCEL, MIN_ACCEL, CurveSpeed, get_curve_accel, get_steering_limit_accel
from openpilot.selfdrive.controls.lib.drive_helpers import MAX_LATERAL_ACCEL_NO_ROLL
from openpilot.selfdrive.controls.tests.test_gwm_follow_distance import Mk4Maneuver
from openpilot.selfdrive.modeld.constants import ModelConstants

T_IDXS = np.array(ModelConstants.T_IDXS)
CURVE_START = 400.
SIGHT = ([50., 75., 100., 150., 200., 300.], [.93, .78, .69, .31, .19, 0.])  # how much of a curve the path shows at each distance, in H6 logs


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
    set_path(msgs['modelV2'], v, (self.x_ego[i] + v * T_IDXS >= CURVE_START) / self.radius * np.interp(v * T_IDXS, *SIGHT))
    return msgs


class TestCurveSpeed(OpenpilotTestCase):
  def test_slows_early_gently_and_only_as_needed(self):
    v0 = 90 * CV.KPH_TO_MS
    for radius in (160., -160., 190.):
      with self.subTest(radius=radius):
        t, x, _, v, _, a, _ = CurveManeuver(v0, radius).evaluate()
        start = np.argmax(x >= CURVE_START)
        self.assertGreater(t[start] - t[np.argmax(a < -0.2)], 3.)
        self.assertGreater(a.min(), MIN_ACCEL)
        self.assertLess(np.abs(np.diff(a)).max() / DT_MDL, 1.01)
        lat_accel = v[start:]**2 / abs(radius)
        self.assertLess(lat_accel.max(), MAX_LAT_ACCEL + 0.3)
        self.assertGreater(lat_accel.min(), MAX_LAT_ACCEL - 0.1)

  def test_gets_to_a_speed_the_steering_can_hold(self):
    # nobody slows down for a curve seen late on the highway
    for kph, radius in ((110, 250.), (120, -300.), (120, 350.)):
      with self.subTest(kph=kph, radius=radius):
        _, x, _, v, _, a, _ = CurveManeuver(kph * CV.KPH_TO_MS, radius).evaluate()
        self.assertLess(v[np.argmax(x >= CURVE_START)]**2 / abs(radius), MAX_LATERAL_ACCEL_NO_ROLL)
        self.assertGreaterEqual(a.min(), MIN_ACCEL)

  def test_never_brakes_harder_than_the_stock_acc(self):
    # too sharp for the speed: the driver has to brake, and is warned
    _, x, _, v, _, a, _ = CurveManeuver(120 * CV.KPH_TO_MS, 200.).evaluate()
    self.assertGreaterEqual(a.min(), -1.2)
    self.assertLess(v[np.argmax(x >= CURVE_START)], 105 * CV.KPH_TO_MS)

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

  def test_the_far_correction_is_only_for_a_sharper_curve_ahead(self):
    model = log.ModelDataV2()
    for near, far, corrected in ((1 / 230., 1 / 230., False), (1 / 230., -1 / 230., False), (0., 1 / 230., True)):
      with self.subTest(near=near, far=far):
        set_path(model, 30., np.where(T_IDXS < 3., near, far))
        plain = get_curve_accel(model, 0., 30., MAX_LATERAL_ACCEL_NO_ROLL)
        self.assertEqual(corrected, get_steering_limit_accel(model, 0., 30.) < plain)

  def test_no_limit_without_a_path(self):
    self.assertEqual(CurveSpeed(DT_MDL).update(log.ModelDataV2(), 0., 25., 0.), ACCEL_MAX)
