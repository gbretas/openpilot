"""H6 MK4 engagement: steering + ACC, or steering only.

  setCruise (stalk detent)  -> steering + ACC, through the car's own buttonEnable
  lkas                      -> steering only: longitudinal is held in override
  brake, regen or stalk UP  -> everything off, as on every other car (pedalPressed / buttonCancel in selfdrived)

carstate turns the stalk gestures into these buttons (opendbc car/gwm/mk4_stalk.py), only with the brake up.
"""
import openpilot.cereal.messaging as messaging
from opendbc.car.structs import car
from openpilot.cereal import log
from openpilot.common.realtime import DT_CTRL
from openpilot.common.swaglog import cloudlog

EventName = log.OnroadEvent.EventName
ButtonType = car.CarState.ButtonEvent.Type

SafetyModel = car.CarParams.SafetyModel
IGNORED_SAFETY_MODES = (SafetyModel.silent, SafetyModel.noOutput)

# pandaStates publishes at 10 Hz against a 100 Hz control loop, so sm['pandaStates'] can still hold a
# pre-arm sample for ~10 frames after an engage. 50 frames (0.5 s) clears that skew with margin.
MISMATCH_FRAMES = int(0.5 / DT_CTRL)


def uses_h6_mads(CP) -> bool:
  """GWM cars with openpilot's own cruise loop: the H6 MK4."""
  return CP.brand == 'gwm' and not CP.pcmCruise


class H6Mads:
  def __init__(self) -> None:
    self.reset()

  def reset(self) -> None:
    self.long_enabled = False
    self.mismatch_counter = 0
    self.mismatch = False

  def data_sample(self, panda_states, engaged: bool) -> None:
    """Flag an engagement the panda is not backing.

    selfdrived already counts this (`mismatch_counter >= 200`) but needs 2 s, and the panda arms off a stalk gesture it
    tracks itself, so the two layers can disagree from the first frame. Route 000000fd--3227e9ca98: openpilot held
    `enabled` for 1.4 s while the panda sat at controls_allowed=0 and rejected every TX, with no alert. Trip at 0.5 s.
    """
    if not engaged:
      self.mismatch_counter = 0
      self.mismatch = False
      return

    allowed = [ps.controlsAllowed for ps in panda_states if ps.safetyModel not in IGNORED_SAFETY_MODES]
    # an empty list means every panda is silent/noOutput: nothing is expected to allow controls
    if allowed and not any(allowed):
      self.mismatch_counter += 1
    else:
      self.mismatch_counter = 0

    if self.mismatch_counter >= MISMATCH_FRAMES and not self.mismatch:
      # latched until disengage: the event is IMMEDIATE_DISABLE, so that follows within a frame
      self.mismatch = True
      cloudlog.error("mads_h6: engaged with no panda allowing controls, disengaging")

  def update(self, *, engaged: bool, lat_engage: bool, acc_engage: bool) -> tuple[bool, bool]:
    """Returns (enable steering only, hold longitudinal in override). Nothing here disengages."""
    if lat_engage:
      self.long_enabled = False
    if acc_engage:
      self.long_enabled = True
    enable_lat = lat_engage and not acc_engage and not engaged
    return enable_lat, (engaged or enable_lat) and not self.long_enabled


class MadsSelfdrived:
  """selfdrived's side: its events, its madsState log and its reset. H6Mads stays the pure rules."""

  def __init__(self, pm=None) -> None:
    self.mads = H6Mads()
    # madsState is only ever sent on these cars, so it gets its own publisher: no socket claimed elsewhere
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
      # reused: ET.OVERRIDE_LONGITUDINAL with an empty alert. A dedicated event would take an EventName ordinal that
      # upstream will reuse; madsState.longEnabled tells the two apart in a log
      events.add(EventName.gasPressedOverride)

  def end_frame(self, enabled: bool) -> None:
    """After selfdriveState: log madsState every frame (a continuous trace), then reset when disengaged. After the
    publish, not before: `controlsMismatch` is ET.IMMEDIATE_DISABLE, so the frame `data_sample` latches `mismatch` is
    the same frame `enabled` goes false."""
    msg = messaging.new_message('madsState')
    msg.valid = True
    ms = msg.madsState
    ms.longEnabled = self.mads.long_enabled
    ms.mismatch = self.mads.mismatch
    ms.mismatchFrames = min(self.mads.mismatch_counter, 0xFFFF)
    self.pm.send('madsState', msg)
    if not enabled:
      self.mads.reset()
