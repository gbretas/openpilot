import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.common.constants import ACCELERATION_DUE_TO_GRAVITY
from openpilot.selfdrive.controls.lib.drive_helpers import MAX_LATERAL_ACCEL_NO_ROLL

MAX_LAT_ACCEL = 2.5  # m/s^2, comfortable
MIN_ACCEL = -1.5
MIN_ACCEL_STEERING_LIMIT = -3.0
MAX_JERK = 1.0
MIN_TIME = 1.0  # s, softens the correction once in the curve
# the path shows less of a curve the farther it is: in H6 logs, about 2/3 of the curvature at 100 m and half or less at 150 m
FAR_GAIN = 0.005  # 1/m
FAR_MAX = 150.  # m


def get_curve_accel(model, roll, v_ego, max_lat_accel, far_gain=0.):
  """The steady accel that gets to every point of the path at max_lat_accel or less"""
  if not len(model.position.x):
    return ACCEL_MAX
  x = np.array(model.position.x)
  yaw_rate = np.array(model.orientationRate.z)
  curvature = np.abs(yaw_rate) / np.maximum(model.velocity.x, 1.)
  curvature += far_gain * np.clip(x, 0., FAR_MAX) * np.maximum(curvature - curvature[0], 0.)  # nothing to add to the curve it is in
  # lat_accel = curvature * v^2 - ACCELERATION_DUE_TO_GRAVITY * roll
  max_v_squared = np.maximum(max_lat_accel + np.sign(yaw_rate) * ACCELERATION_DUE_TO_GRAVITY * roll, 0.5) / np.maximum(curvature, 1e-5)
  distance = np.maximum(x, max(v_ego, 1.) * MIN_TIME)
  return min(float(np.min((max_v_squared - v_ego**2) / (2 * distance))), ACCEL_MAX)


def get_steering_limit_accel(model, roll, v_ego):
  """The same for what the steering is allowed to hold, past which the car runs wide"""
  return get_curve_accel(model, roll, v_ego, MAX_LATERAL_ACCEL_NO_ROLL, FAR_GAIN)


class CurveSpeed:
  """Accel limit for the curves ahead: gentle down to a comfortable speed, harder only to one the steering can hold"""
  def __init__(self, dt):
    self.dt = dt
    self.reset()

  def reset(self):
    self.accel = ACCEL_MAX

  def update(self, model, roll, v_ego, a_prev):
    target = min(max(get_curve_accel(model, roll, v_ego, MAX_LAT_ACCEL), MIN_ACCEL),
                 max(get_steering_limit_accel(model, roll, v_ego), MIN_ACCEL_STEERING_LIMIT))
    max_step = MAX_JERK * self.dt
    self.accel = float(np.clip(target, min(self.accel, a_prev) - max_step, self.accel + max_step))
    return self.accel
