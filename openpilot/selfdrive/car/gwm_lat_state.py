"""H6 MK4: log why steering is not applied while engaged, nothing on screen tells it."""
from typing import cast

import openpilot.cereal.messaging as messaging
from openpilot.cereal import custom
from opendbc.car.structs import car
from opendbc.car.gwm.carcontroller import CarController
from opendbc.car.gwm.carstate import CarState
from opendbc.car.interfaces import CarInterfaceBase

Reason = custom.GwmLatState.Reason

A_RX_OBEYING = 1


def lat_block_reason(CS: car.CarState, CC: car.CarControl, override_active: bool, return_wait: bool, a_rx: int) -> int:
  if not CC.enabled:
    return Reason.none
  if not CC.latActive:
    # controlsd's standstill
    return Reason.standstill if CS.standstill or abs(CS.vEgo) <= 0.3 else Reason.inactive
  # the EPS is not meant to obey while the carcontroller leaves the wheel to the driver
  if override_active:
    return Reason.wheelReturning if return_wait else Reason.driverOverride
  return Reason.none if a_rx == A_RX_OBEYING else Reason.epsNotObeying


class GwmLatStatePublisher:
  def __init__(self, CI: CarInterfaceBase):
    self.CS = cast(CarState, CI.CS)
    self.CC = cast(CarController, CI.CC)
    self.pm = messaging.PubMaster(['gwmLatState'])
    self.reason: int = Reason.none
    self.frames = 0

  def publish(self, CS: car.CarState, CC: car.CarControl) -> None:
    a_rx = int(self.CS.eps_stock_values.get("A_RX_STEER_REQUESTED", A_RX_OBEYING))  # empty before the first update
    reason = lat_block_reason(CS, CC, self.CC.override_active, self.CC.return_wait, a_rx)
    if reason != self.reason:
      self.frames = 0
    if reason != Reason.none:
      self.frames += 1
    self.reason = reason

    msg = messaging.new_message('gwmLatState')
    msg.valid = True
    gs = msg.gwmLatState
    gs.reason = reason
    gs.frames = min(self.frames, 0xFFFF)
    gs.aRx = a_rx
    gs.driverTorque = float(CS.steeringTorque)
    gs.angleErrorDeg = float(CC.actuators.steeringAngleDeg - CS.steeringAngleDeg)
    self.pm.send('gwmLatState', msg)
