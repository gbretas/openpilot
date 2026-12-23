from opendbc.car.structs import car
from openpilot.common.realtime import DT_CTRL

ButtonType = car.CarState.ButtonEvent.Type

DOUBLE_PULL_FRAMES = int(1. / DT_CTRL)


class GwmFlex:
  """H6 MK4 flex engage: a gentle stalk DOWN is steering only, the detent adds the ACC and a second one within 1 s steering too.
  Holding the detent brings back what was on, unless that same pull engaged and has ended since. The brake and any UP end both,
  as in the default mode."""
  def __init__(self, op_long: bool):
    self.op_long = op_long  # without it, a single detent is the car's own ACC, with openpilot off
    self.lat = False
    self.long = False
    self.last_engaged = (False, True)
    self.enabled_prev = False
    self.ended = False  # openpilot disengaged since the last detent
    self.double_pull_frames = 0

  def update(self, CS: car.CarState, enabled: bool) -> bool:
    """True on a gesture that engages"""
    if not enabled:
      if self.enabled_prev:
        self.last_engaged = (self.lat, self.long)
        self.ended = True
        self.double_pull_frames = 0
      self.lat = self.long = False
    self.enabled_prev = enabled
    self.double_pull_frames = max(0, self.double_pull_frames - 1)
    if CS.brakePressed or any(b.type == ButtonType.cancel for b in CS.buttonEvents):
      self.double_pull_frames = 0  # they end the car's own ACC too

    engage = False
    for b in CS.buttonEvents:
      if not b.pressed:
        continue
      if b.type == ButtonType.lkas:
        self.lat, self.long = True, False
        engage = not CS.standstill
      elif b.type == ButtonType.setCruise:
        self.lat |= self.double_pull_frames > 0
        self.long = True
        self.ended = False
        self.double_pull_frames = DOUBLE_PULL_FRAMES
        engage = self.lat or self.op_long
      elif b.type == ButtonType.resumeCruise and not self.lat and not self.ended:
        self.lat, self.long = self.last_engaged
        engage = self.lat or self.op_long
    return engage
