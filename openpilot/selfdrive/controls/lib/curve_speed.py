import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.common.constants import ACCELERATION_DUE_TO_GRAVITY

MAX_LAT_ACCEL = 2.5  # m/s^2, 0.5 under what the steering is allowed to hold
MIN_ACCEL = -1.5
MAX_JERK = 1.0
MIN_TIME = 1.0  # s, softens the correction once in the curve


class CurveSpeed:
  """Accel limit: the steady accel that gets to every point of the path at a comfortable speed"""
  def __init__(self, dt):
    self.dt = dt
    self.reset()

  def reset(self):
    self.accel = ACCEL_MAX

  def update(self, model, roll, v_ego, a_prev):
    target = ACCEL_MAX
    if len(model.position.x):
      # lat_accel = curvature * v^2 - ACCELERATION_DUE_TO_GRAVITY * roll
      curvature = np.array(model.orientationRate.z) / np.maximum(model.velocity.x, 1.0)
      max_lat_accel = np.maximum(MAX_LAT_ACCEL + np.sign(curvature) * ACCELERATION_DUE_TO_GRAVITY * roll, 0.5)
      max_v_squared = max_lat_accel / np.maximum(np.abs(curvature), 1e-5)
      distance = np.maximum(model.position.x, max(v_ego, 1.0) * MIN_TIME)
      target = np.clip(np.min((max_v_squared - v_ego**2) / (2 * distance)), MIN_ACCEL, ACCEL_MAX)

    max_step = MAX_JERK * self.dt
    self.accel = float(np.clip(target, min(self.accel, a_prev) - max_step, self.accel + max_step))
    return self.accel
