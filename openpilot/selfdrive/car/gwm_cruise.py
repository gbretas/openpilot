"""H6 MK4 set speed: the cluster shows the camera's, so openpilot's follows the camera's rules."""
import math
import numpy as np

from opendbc.car.structs import car
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.car.cruise import CRUISE_LONG_PRESS, V_CRUISE_MAX, VCruiseHelper
from openpilot.selfdrive.selfdrived.mads_h6 import uses_h6_mads

ButtonType = car.CarState.ButtonEvent.Type

GWM_V_CRUISE_MIN = 30  # kph, the camera's
GWM_V_CRUISE_STEP = 5  # kph, the camera's
GAS_SET_SPEED_MARGIN = 2  # kph
LONG_ENGAGE_WINDOW = int(0.5 / DT_CTRL)  # from a setCruise press to its longActive


class GwmVCruiseHelper(VCruiseHelper):
  def __init__(self, CP):
    super().__init__(CP)
    self.set_press_frames = 0
    self.gas_override = False

  def should_initialize(self, CS, enabled: bool, enabled_prev: bool, long_active: bool, long_active_prev: bool) -> bool:
    # a detent on steering only adds ACC with no enabled edge. longActive also rises after a gas override, which must
    # keep the set speed, and only once the pedal is up
    if not long_active and any(b.type == ButtonType.setCruise and b.pressed for b in CS.buttonEvents):
      self.set_press_frames = LONG_ENGAGE_WINDOW
    elif self.set_press_frames > 0 and not CS.gasPressed:
      self.set_press_frames -= 1

    long_engage = self.set_press_frames > 0 and enabled_prev and long_active and not long_active_prev
    if long_active or not enabled:
      self.set_press_frames = 0
    return (enabled and not enabled_prev) or long_engage

  def update_v_cruise(self, CS, enabled, is_metric):
    # available follows the gear: keep the set speed out of D, where upstream unsets it
    if CS.cruiseState.available:
      super().update_v_cruise(CS, enabled, is_metric)

  def _update_v_cruise_non_pcm(self, CS, enabled, is_metric):
    # carstate turns every wheel click into a long press, and an UP and a DOWN can overlap. The camera steps in km/h
    # whatever the unit on the comma screen
    for button, timer in self.button_timers.items():
      if enabled and timer and timer % CRUISE_LONG_PRESS == 0 and self.button_change_states[button]["enabled"]:
        steps = self.v_cruise_kph / GWM_V_CRUISE_STEP
        steps = math.floor(steps) + 1 if button == ButtonType.accelCruise else math.ceil(steps) - 1
        self.v_cruise_kph = float(np.clip(steps * GWM_V_CRUISE_STEP, GWM_V_CRUISE_MIN, V_CRUISE_MAX))

  def update_gas_set_speed(self, CS, enabled: bool, long_active: bool, long_active_prev: bool) -> None:
    # releasing the gas over the set speed raises it to the current speed. The carcontroller clicks the camera up to it
    if not enabled or not CS.cruiseState.available:
      self.gas_override = False
      return
    if CS.gasPressed:
      if long_active or long_active_prev:
        self.gas_override = True
      return
    if self.gas_override:
      self.gas_override = False
      v_release = round(CS.vEgo * CV.MS_TO_KPH)
      v_set = int(v_release / GWM_V_CRUISE_STEP + 0.5) * GWM_V_CRUISE_STEP
      if self.v_cruise_initialized and v_release > self.v_cruise_kph + GAS_SET_SPEED_MARGIN and v_set > self.v_cruise_kph:
        self.v_cruise_kph = float(np.clip(v_set, GWM_V_CRUISE_MIN, V_CRUISE_MAX))
        self.v_cruise_cluster_kph = self.v_cruise_kph

  def initialize_v_cruise(self, CS, initial_speed: int) -> None:
    # the camera engages at the current speed: no resume, no InitialCruiseSpeedKph
    self.v_cruise_kph = int(round(np.clip(CS.vEgo * CV.MS_TO_KPH, GWM_V_CRUISE_MIN, V_CRUISE_MAX)))
    # nor a wheel click from before the engage
    for state in self.button_change_states.values():
      state["enabled"] = False
    self.v_cruise_cluster_kph = self.v_cruise_kph


def v_cruise_helper(CP) -> VCruiseHelper:
  return GwmVCruiseHelper(CP) if uses_h6_mads(CP) else VCruiseHelper(CP)
