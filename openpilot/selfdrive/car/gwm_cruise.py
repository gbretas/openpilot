"""H6 MK4 set speed: the cluster shows the camera's, so openpilot's follows the camera's rules."""
import math
import numpy as np

from opendbc.car.structs import car
from openpilot.common.constants import CV
from openpilot.selfdrive.car.cruise import CRUISE_LONG_PRESS, V_CRUISE_MAX, VCruiseHelper

ButtonType = car.CarState.ButtonEvent.Type

GWM_V_CRUISE_MIN = 30  # kph, the camera's
GWM_V_CRUISE_STEP = 5  # kph, the camera's
GAS_SET_SPEED_MARGIN = 2  # kph


class GwmVCruiseHelper(VCruiseHelper):
  def __init__(self, CP):
    super().__init__(CP)
    self.gas_override = False
    self.steering_only = False  # flex engage: the last pull was a gentle one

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

  def update_acc_added(self, CS, CC):
    for b in CS.buttonEvents:
      if b.type in (ButtonType.lkas, ButtonType.setCruise):
        self.steering_only = b.type == ButtonType.lkas
    # flex engage: the detent adds the ACC to steering, at the current speed as on an engage
    if CC.enabled and not CC.longActive and not self.gas_override and any(b.type == ButtonType.setCruise and b.pressed for b in CS.buttonEvents):
      self.initialize_v_cruise(CS, 0)

  def update_gas_set_speed(self, CS, CC):
    # releasing the gas over the set speed raises it to the current speed. The carcontroller clicks the camera up to it
    if CS.gasPressed and CC.enabled:
      self.gas_override |= CC.longActive  # carControl lags carState, so it is still active on the first pressed frame
      return

    if self.gas_override and CC.enabled:
      v_release = round(CS.vEgo * CV.MS_TO_KPH)
      if v_release > self.v_cruise_kph + GAS_SET_SPEED_MARGIN:
        v_cruise_kph = round(v_release / GWM_V_CRUISE_STEP) * GWM_V_CRUISE_STEP
        self.v_cruise_kph = self.v_cruise_cluster_kph = float(np.clip(v_cruise_kph, self.v_cruise_kph, V_CRUISE_MAX))
    self.gas_override = False

  def initialize_v_cruise(self, CS, initial_speed: int) -> None:
    # the camera engages at the current speed: no resume, no InitialCruiseSpeedKph
    self.v_cruise_kph = int(round(np.clip(CS.vEgo * CV.MS_TO_KPH, GWM_V_CRUISE_MIN, V_CRUISE_MAX)))
    self.v_cruise_cluster_kph = self.v_cruise_kph
    # nor a wheel click from before the engage
    for state in self.button_change_states.values():
      state["enabled"] = False
    # the ACC engaged with the driver on the gas starts out overridden
    self.gas_override = CS.gasPressed and not self.steering_only
