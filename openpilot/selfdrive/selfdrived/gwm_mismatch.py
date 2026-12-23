from opendbc.car.structs import car
from openpilot.cereal import log
from openpilot.common.realtime import DT_CTRL

EventName = log.OnroadEvent.EventName
SafetyModel = car.CarParams.SafetyModel

IGNORED_SAFETY_MODES = (SafetyModel.silent, SafetyModel.noOutput)
MISMATCH_FRAMES = int(0.5 / DT_CTRL)  # pandaStates is 10 Hz, it can lag an engage by ~10 frames


class GwmMismatch:
  """H6 MK4: the panda judges the stalk by itself and can refuse an engage. Trips in 0.5 s, selfdrived's own takes 2 s"""
  def __init__(self) -> None:
    self.frames = 0

  def update(self, events, panda_states, enabled: bool) -> None:
    allowed = [ps.controlsAllowed for ps in panda_states if ps.safetyModel not in IGNORED_SAFETY_MODES]
    self.frames = self.frames + 1 if enabled and allowed and not any(allowed) else 0
    if self.frames >= MISMATCH_FRAMES:
      events.add(EventName.controlsMismatch)
