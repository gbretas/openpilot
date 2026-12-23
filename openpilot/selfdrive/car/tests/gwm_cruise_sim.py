"""card's own state_update, with the car and the sockets stubbed out."""
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from opendbc.car.structs import car
from openpilot.common.constants import CV
from openpilot.selfdrive.car.card import Car
from openpilot.selfdrive.car.cruise import V_CRUISE_INITIAL
from openpilot.selfdrive.car.gwm_cruise import v_cruise_helper

ButtonEvent = car.CarState.ButtonEvent
ButtonType = car.CarState.ButtonEvent.Type


def make_cp(brand="gwm", pcm_cruise=False):
  return car.CarParams(brand=brand, pcmCruise=pcm_cruise)


class CardSim:
  def __init__(self, CP, is_metric=True):
    self.card = card = Car.__new__(Car)
    card.v_cruise_helper = self.h = v_cruise_helper(CP)
    card.CI = cast(Any, SimpleNamespace(update=lambda _: self.CS))
    card.RI = cast(Any, SimpleNamespace(update=lambda _: None))
    card.can_sock = cast(Any, None)
    card.can_rcv_cum_timeout_counter = 0
    card.sm = sm = mock.MagicMock()
    sm.__getitem__.side_effect = lambda _: self.CC
    card.is_metric = is_metric
    card.initial_cruise_speed = V_CRUISE_INITIAL
    card.CC_prev = car.CarControl.new_message()
    card.CS_prev = car.CarState.new_message()

  def step(self, kph, enabled, long_active, buttons=(), gas=False, n=1, available=True):
    for _ in range(n):
      self.CS = car.CarState(vEgo=kph * CV.KPH_TO_MS, gasPressed=gas, cruiseState={"available": available})
      self.CS.buttonEvents = [ButtonEvent(type=t, pressed=p) for t, p in buttons]
      self.CC = car.CarControl.new_message(enabled=enabled, longActive=long_active)
      with mock.patch("openpilot.cereal.messaging.drain_sock_raw", return_value=[]):
        self.card.state_update()
      self.card.CC_prev, self.card.CS_prev = self.CC, self.CS
    assert self.CS.vCruise == self.CS.vCruiseCluster
    return self.CS.vCruise
