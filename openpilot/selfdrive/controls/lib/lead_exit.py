from openpilot.cereal import log
from opendbc.car.interfaces import ACCEL_MAX

MIN_TIME = 1.0  # s, followed for less than this it was not the car ahead yet
DISTANCE_GAIN = 0.15  # the camera slides to the next car over a few frames
MIN_JUMP = 3.  # m, farther by this and by MAX_JUMP_RATIO it is another car
MAX_JUMP_RATIO = 0.25


def get_wait_time(personality):
  # s, the camera lets go of a car still leaving the lane: in H6 logs, half were out in 1 s, 3/4 in 1.5 s and 9/10 in 2.5 s
  if personality==log.LongitudinalPersonality.relaxed:
    return 2.5
  elif personality==log.LongitudinalPersonality.standard:
    return 1.5
  elif personality==log.LongitudinalPersonality.aggressive:
    return 1.0
  else:
    raise NotImplementedError("Longitudinal personality not supported")


def get_exit_jerk(personality):
  # m/s^3, speeding up after the wait
  if personality==log.LongitudinalPersonality.relaxed:
    return 0.6
  elif personality==log.LongitudinalPersonality.standard:
    return 1.0
  elif personality==log.LongitudinalPersonality.aggressive:
    return 1.5
  else:
    raise NotImplementedError("Longitudinal personality not supported")


class LeadExit:
  """Accel limit for when the car ahead is gone: no speeding up until it had time to leave the lane or come back. It never brakes"""
  def __init__(self, dt):
    self.dt = dt
    self.reset()

  def reset(self):
    self.accel = ACCEL_MAX
    self.follow_time = 0.
    self.wait_time = 0.
    self.d_rel = 0.

  def update(self, lead, a_prev, personality):
    self.wait_time = max(self.wait_time - self.dt, 0.)
    if lead.present and (self.follow_time == 0. or lead.dRel < self.d_rel + max(MIN_JUMP, MAX_JUMP_RATIO * self.d_rel)):
      self.d_rel += (lead.dRel - self.d_rel) * (DISTANCE_GAIN if self.follow_time > 0. else 1.)
      self.follow_time += self.dt
    else:
      if self.follow_time > MIN_TIME:
        self.wait_time = get_wait_time(personality)
        self.accel = max(a_prev, 0.)
      self.follow_time = 0.

    if self.wait_time == 0.:
      self.accel = min(self.accel + get_exit_jerk(personality) * self.dt, ACCEL_MAX)
    return self.accel
