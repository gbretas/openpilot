"""H6 MK4 engagement: setCruise (stalk detent) is steering + ACC, lkas is steering only.
The brake and any stalk UP end both, as on every other car."""
import openpilot.cereal.messaging as messaging
from opendbc.car.structs import car
from openpilot.cereal import log
from openpilot.common.realtime import DT_CTRL
from openpilot.common.swaglog import cloudlog

EventName = log.OnroadEvent.EventName
ButtonType = car.CarState.ButtonEvent.Type

SafetyModel = car.CarParams.SafetyModel
IGNORED_SAFETY_MODES = (SafetyModel.silent, SafetyModel.noOutput)

MISMATCH_FRAMES = int(0.5 / DT_CTRL)  # pandaStates is 10 Hz, it can lag an engage by ~10 frames


def uses_h6_mads(CP) -> bool:
  # the only GWM without pcmCruise is the H6 MK4
  return CP.brand == 'gwm' and not CP.pcmCruise


class H6Mads:
  def __init__(self) -> None:
    self.reset()

  def reset(self) -> None:
    self.long_enabled = False
    self.mismatch_counter = 0
    self.mismatch = False

  def data_sample(self, panda_states, engaged: bool) -> None:
    # selfdrived's own controlsMismatch takes 2 s. The panda judges the stalk by itself, so it can refuse an engage
    if not engaged:
      self.mismatch_counter = 0
      self.mismatch = False
      return

    allowed = [ps.controlsAllowed for ps in panda_states if ps.safetyModel not in IGNORED_SAFETY_MODES]
    if allowed and not any(allowed):
      self.mismatch_counter += 1
    else:
      self.mismatch_counter = 0

    if self.mismatch_counter >= MISMATCH_FRAMES and not self.mismatch:
      self.mismatch = True
      cloudlog.error("mads_h6: engaged with no panda allowing controls, disengaging")

  def update(self, *, engaged: bool, lat_engage: bool, acc_engage: bool) -> tuple[bool, bool]:
    """Returns (enable steering only, hold longitudinal in override)"""
    if lat_engage:
      self.long_enabled = False
    if acc_engage:
      self.long_enabled = True
    enable_lat = lat_engage and not acc_engage and not engaged
    return enable_lat, (engaged or enable_lat) and not self.long_enabled


class MadsSelfdrived:
  def __init__(self, pm=None) -> None:
    self.mads = H6Mads()
    self.pm = pm if pm is not None else messaging.PubMaster(['madsState'])

  def add_events(self, events, CS, panda_states, enabled: bool) -> None:
    self.mads.data_sample(panda_states, enabled)
    if self.mads.mismatch:
      events.add(EventName.controlsMismatch)
    lat_engage = any(be.type == ButtonType.lkas and be.pressed for be in CS.buttonEvents)
    enable_lat, override_long = self.mads.update(engaged=enabled, lat_engage=lat_engage, acc_engage=CS.buttonEnable)
    if enable_lat:
      events.add(EventName.buttonEnable)
    if override_long:
      events.add(EventName.gasPressedOverride)

  def end_frame(self, enabled: bool) -> None:
    # log before the reset: a mismatch disengages on its own frame
    msg = messaging.new_message('madsState')
    msg.valid = True
    ms = msg.madsState
    ms.longEnabled = self.mads.long_enabled
    ms.mismatch = self.mads.mismatch
    ms.mismatchFrames = min(self.mads.mismatch_counter, 0xFFFF)
    self.pm.send('madsState', msg)
    if not enabled:
      self.mads.reset()
