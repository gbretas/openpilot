from typing import Any, cast
from unittest import mock

from opendbc.car import gen_empty_fingerprint
from opendbc.car.car_helpers import interfaces
from opendbc.car.gwm.values import CAR as GWM
from opendbc.car.structs import car
from opendbc.car.toyota.values import CAR as TOYOTA
from openpilot.common.constants import CV
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.car.card import Car
from openpilot.selfdrive.car.cruise import V_CRUISE_INITIAL, V_CRUISE_MAX, V_CRUISE_MIN, V_CRUISE_UNSET
from openpilot.selfdrive.car.gwm_cruise import GAS_SET_SPEED_MARGIN

ButtonEvent = car.CarState.ButtonEvent
ButtonType = car.CarState.ButtonEvent.Type
UP, DOWN = ButtonType.accelCruise, ButtonType.decelCruise


class CardSim:
  """card with the car's CAN and carControl stubbed out"""
  def __init__(self, platform=GWM.GWM_HAVAL_H6_MK4, is_metric=True):
    CI = interfaces[platform]
    CP = CI.get_params(platform, gen_empty_fingerprint(), [], True, False, False)
    CP.pcmCruise = False
    with mock.patch("openpilot.selfdrive.car.card.Params"):
      self.card = Car(CI=CI(CP), RI=mock.Mock())
    self.card.CI = cast(Any, mock.Mock(update=lambda _: self.CS))
    self.card.sm = mock.MagicMock()
    self.card.sm.__getitem__.side_effect = lambda _: self.CC
    self.card.is_metric = is_metric
    self.card.initial_cruise_speed = V_CRUISE_INITIAL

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


def _engaged_at(kph, **kwargs):
  sim = CardSim(**kwargs)
  sim.step(kph, False, False)
  assert sim.step(kph, True, True, n=10) == kph
  return sim


def _press_gas(sim, kph):
  sim.step(kph, True, True, gas=True)  # carControl lags a frame
  return sim.step(kph, True, False, gas=True, n=50)


def _wheel(sim, kph, button):
  # carstate stretches a click into a 54-frame press
  sim.step(kph, True, True, buttons=[(button, True)])
  sim.step(kph, True, True, n=53)
  return sim.step(kph, True, True, buttons=[(button, False)])


def _overlapping_up_down(sim, kph):
  # the UP press ends on the frame the DOWN one becomes a long press
  sim.step(kph, True, True, buttons=[(UP, True)])
  sim.step(kph, True, True, n=3)
  sim.step(kph, True, True, buttons=[(DOWN, True)])
  sim.step(kph, True, True, n=49)
  sim.step(kph, True, True, buttons=[(UP, False)])
  return sim.step(kph, True, True, n=3)


class TestGwmGasSetSpeed(OpenpilotTestCase):
  def test_release_lands_on_the_camera_grid(self):
    for v_release, v_set in ((83, 85), (88, 90), (91.4, 90), (97.4, 95), (103, 105)):
      sim = _engaged_at(80)
      assert _press_gas(sim, v_release) == 80
      assert sim.step(v_release, True, False) == v_set, v_release
      assert sim.step(v_release, True, True, n=10) == v_set, v_release

  def test_small_overshoot_keeps_the_set_speed(self):
    sim = _engaged_at(80)
    _press_gas(sim, 80 + GAS_SET_SPEED_MARGIN)
    assert sim.step(80 + GAS_SET_SPEED_MARGIN, True, False) == 80

  def test_never_lowers_the_set_speed(self):
    sim = _engaged_at(100)
    _press_gas(sim, 60)
    assert sim.step(60, True, False) == 100

  def test_clipped_to_max(self):
    sim = _engaged_at(120)
    _press_gas(sim, 170)
    assert sim.step(170, True, False) == V_CRUISE_MAX

  def test_gas_without_openpilot_acc_does_nothing(self):
    sim = _engaged_at(80)
    sim.step(80, True, False, n=50)
    sim.step(110, True, False, gas=True, n=50)
    assert sim.step(110, True, False) == 80

  def test_engage_on_the_gas(self):
    # as an override: the release raises the set speed to the current one
    for pull, v_set in ((ButtonType.setCruise, 80), (ButtonType.lkas, 40)):  # lkas: flex engage, steering only
      with self.subTest(pull=pull):
        sim = CardSim()
        sim.step(40, False, False, gas=True, buttons=[(pull, True), (pull, False)])
        assert sim.step(40, True, False, gas=True) == 40
        assert sim.step(80, True, False, gas=True, n=50) == 40
        assert sim.step(80, True, False) == v_set

  def test_acc_added_to_steering_on_the_gas(self):
    sim = CardSim()
    sim.step(80, False, False, gas=True, buttons=[(ButtonType.lkas, True), (ButtonType.lkas, False)])
    assert sim.step(80, True, False, gas=True, n=50) == 80
    detent = [(ButtonType.setCruise, True), (ButtonType.setCruise, False)]
    assert sim.step(60, True, False, gas=True, buttons=detent) == 60  # not the 80 of the gentle pull
    sim.step(90, True, False, gas=True, n=50)
    assert sim.step(90, True, False) == 90

  def test_disengage_on_the_gas_does_nothing(self):
    sim = _engaged_at(80)
    _press_gas(sim, 110)
    sim.step(110, False, False, gas=True)
    assert sim.step(110, False, False) == 80


class TestGwmWheel(OpenpilotTestCase):
  def test_click_moves_to_the_next_multiple_of_5(self):
    for start, up, down in ((60, 65, 55), (63, 65, 60)):
      assert _wheel(_engaged_at(start), start, UP) == up
      assert _wheel(_engaged_at(start), start, DOWN) == down

  def test_steps_in_kph_with_imperial_units(self):
    sim = CardSim(is_metric=False)
    sim.step(60, False, False)
    sim.step(60, True, True)
    assert _wheel(sim, 60, UP) == 65

  def test_limits(self):
    sim = _engaged_at(35)
    assert _wheel(sim, 35, DOWN) == 30
    assert _wheel(sim, 35, DOWN) == 30
    assert _wheel(_engaged_at(V_CRUISE_MAX), 100, UP) == V_CRUISE_MAX

  def test_overlapping_clicks_both_count(self):
    assert _overlapping_up_down(_engaged_at(60), 60) == 60

  def test_click_cut_by_leaving_drive_does_not_block_later_ones(self):
    sim = _engaged_at(60)
    sim.step(60, True, True, buttons=[(DOWN, True)])
    sim.step(60, False, False, n=100, available=False)  # its release is never seen
    sim.step(60, False, False, n=48)
    sim.step(60, True, True)
    assert _wheel(sim, 60, UP) == 65

  def test_down_on_the_gas_steps_down(self):
    sim = _engaged_at(60)
    sim.step(73, True, True, gas=True, buttons=[(DOWN, True)])
    assert sim.step(73, True, False, gas=True, n=53) == 55


class TestGwmEngage(OpenpilotTestCase):
  def test_engages_at_30_at_least(self):
    sim = CardSim()
    sim.step(14, False, False)
    assert sim.step(14, True, True) == 30

  def test_wheel_up_on_the_engage_frame_is_not_a_resume(self):
    sim = _engaged_at(100)
    sim.step(40, False, False, n=5)
    sim.step(40, False, False, buttons=[(UP, True)])
    assert sim.step(40, True, True) == 40

  def test_click_in_flight_does_not_move_the_new_set_speed(self):
    sim = _engaged_at(80)
    sim.step(80, True, True, buttons=[(DOWN, True)])
    sim.step(50, False, False, n=10)
    assert sim.step(50, True, True, n=60) == 50

  def test_only_an_engage_sets_the_current_speed(self):
    sim = _engaged_at(80)
    assert sim.step(95, True, True, buttons=[(ButtonType.setCruise, True), (ButtonType.setCruise, False)], n=5) == 80
    sim.step(95, False, False)
    assert sim.step(95, True, True) == 95

  def test_acc_added_to_steering_sets_the_current_speed(self):
    sim = _engaged_at(40)
    sim.step(40, True, False, n=50)  # flex engage: steering only
    assert sim.step(80, True, False, n=50) == 40
    assert sim.step(80, True, False, buttons=[(ButtonType.setCruise, True), (ButtonType.setCruise, False)]) == 80
    assert sim.step(80, True, True, n=50) == 80

  def test_detent_on_the_gas_keeps_the_set_speed(self):
    sim = _engaged_at(80)
    _press_gas(sim, 60)
    assert sim.step(60, True, False, gas=True, buttons=[(ButtonType.setCruise, True), (ButtonType.setCruise, False)]) == 80

  def test_set_speed_stays_after_disengaging(self):
    sim = CardSim()
    assert sim.step(0, False, False, available=False) == V_CRUISE_UNSET  # nothing set yet
    sim.step(80, False, False)
    sim.step(80, True, True)
    assert sim.step(50, False, False, n=100) == 80
    assert sim.step(0, False, False, n=100, available=False) == 80  # parked


class TestOtherCars(OpenpilotTestCase):
  def test_upstream_set_speed(self):
    sim = _engaged_at(80, platform=TOYOTA.TOYOTA_COROLLA_TSS2)
    _press_gas(sim, 110)
    assert sim.step(110, True, False) == 80
    assert sim.step(110, False, False, available=False) == V_CRUISE_UNSET

    sim = _engaged_at(50, platform=TOYOTA.TOYOTA_COROLLA_TSS2)
    for _ in range(10):
      v_cruise = _wheel(sim, 50, DOWN)
    assert v_cruise == V_CRUISE_MIN

  def test_upstream_overlapping_clicks(self):
    # upstream ends the frame on a long press release, so the DOWN is lost
    assert _overlapping_up_down(_engaged_at(60, platform=TOYOTA.TOYOTA_COROLLA_TSS2), 60) == 65
