from typing import Any, cast
from unittest import mock

from opendbc.car import gen_empty_fingerprint
from opendbc.car.gwm.interface import CarInterface
from opendbc.car.gwm.values import CAR
from opendbc.car.structs import car
from openpilot.cereal import log
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.car.gwm_lat_state import GwmLatStatePublisher


class TestGwmLatState(OpenpilotTestCase):
  def setUp(self):
    super().setUp()
    self.CI = cast(Any, CarInterface(CarInterface.get_params(CAR.GWM_HAVAL_H6_MK4, gen_empty_fingerprint(), [], True, False, False)))
    self.publisher = GwmLatStatePublisher(self.CI)
    self.publisher.pm = self.pm = mock.Mock()

  def _publish(self, a_rx=1, override=False, return_wait=False, enabled=True, lat_active=True, v_ego=10., standstill=False):
    self.CI.CS.eps_stock_values = {} if a_rx is None else {"A_RX_STEER_REQUESTED": a_rx}
    self.CI.CC.lat_latch.override_active = override
    self.CI.CC.lat_latch.return_wait = return_wait
    CS = car.CarState.new_message(vEgo=v_ego, standstill=standstill, steeringTorque=-42.5, steeringAngleDeg=10.)
    CC = car.CarControl.new_message(enabled=enabled, latActive=lat_active)
    CC.actuators.steeringAngleDeg = 12.5
    self.publisher.publish(CS, CC)
    with log.Event.from_bytes(self.pm.send.call_args.args[1].to_bytes()) as msg:
      return msg.gwmLatState.as_builder()

  def _reason(self, **kwargs):
    return str(self._publish(**kwargs).reason)

  def test_reasons(self):
    assert self._reason() == "none"
    assert self._reason(a_rx=None) == "none"  # no EPS frame yet
    assert self._reason(enabled=False, override=True, a_rx=2) == "none"
    assert self._reason(a_rx=0) == self._reason(a_rx=2) == "epsNotObeying"
    # the driver explains an EPS that does not obey
    assert self._reason(override=True, a_rx=2) == "driverOverride"
    assert self._reason(override=True, return_wait=True, a_rx=2) == "wheelReturning"

  def test_lat_inactive(self):
    assert self._reason(lat_active=False) == "inactive"
    assert self._reason(lat_active=False, v_ego=0., standstill=True) == "standstill"
    assert self._reason(lat_active=False, v_ego=0.2) == "standstill"  # controlsd drops latActive while still rolling

  def test_frames(self):
    assert [self._publish(a_rx=2).frames for _ in range(3)] == [1, 2, 3]
    assert self._publish(override=True).frames == 1
    assert self._publish().frames == 0

    self._publish(a_rx=2)
    self.publisher.frames = 0xFFFF
    assert self._publish(a_rx=2).frames == 0xFFFF

  def test_values(self):
    gs = self._publish(a_rx=2)
    assert (gs.aRx, gs.driverTorque, gs.angleErrorDeg) == (2, -42.5, 2.5)
