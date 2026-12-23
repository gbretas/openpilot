"""The set speed when a detent adds ACC to steering only"""
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.car.gwm_cruise import LONG_ENGAGE_WINDOW
from openpilot.selfdrive.car.tests.gwm_cruise_sim import ButtonType, CardSim, make_cp


def _lat_only_then_detent(sim, lag=2, lat_kph=30):
  # steering only (lkas) at lat_kph: enabled rises, longActive stays false
  sim.step(lat_kph, False, False)
  assert sim.step(lat_kph, True, False) == lat_kph
  # driver accelerates by foot to 100 km/h, steering only
  for _ in range(300):
    sim.step(100, True, False)
  # detent: setCruise press reaches card, longActive comes back `lag` frames later
  sim.step(100, True, False, [(ButtonType.setCruise, True)])
  for _ in range(lag - 1):
    sim.step(100, True, False)
  return sim.step(100, True, True)


class TestCruiseMads(OpenpilotTestCase):
  def test_detent_from_lat_only_uses_current_speed(self):
    assert _lat_only_then_detent(CardSim(make_cp())) == 100

  def test_detent_with_a_slow_round_trip_still_initializes(self):
    assert _lat_only_then_detent(CardSim(make_cp()), lag=LONG_ENGAGE_WINDOW - 1) == 100

  def test_unrelated_long_edge_after_the_window_does_not_reinitialize(self):
    assert _lat_only_then_detent(CardSim(make_cp()), lag=LONG_ENGAGE_WINDOW + 5) == 30

  def test_detent_with_the_gas_held_initializes_on_release(self):
    sim = CardSim(make_cp())
    sim.step(30, False, False)
    sim.step(30, True, False)
    sim.step(100, True, False, [(ButtonType.setCruise, True)], gas=True)
    for _ in range(LONG_ENGAGE_WINDOW * 2):
      sim.step(100, True, False, gas=True)
    sim.step(100, True, False)
    assert sim.step(100, True, True) == 100

  def test_gas_override_end_keeps_the_set_speed(self):
    # ACC live at 80, driver overtakes on the gas to 110 and lifts: longActive rises again with no
    # setCruise press, so the set speed must stay 80 -- this is the normal "overtake, lift, resume".
    sim = CardSim(make_cp())
    sim.step(80, False, False, [(ButtonType.setCruise, True)])
    assert sim.step(80, True, True) == 80
    for _ in range(100):
      sim.step(110, True, False)
    assert sim.step(110, True, True) == 80

  def test_detent_while_long_already_active_does_not_reinitialize(self):
    sim = CardSim(make_cp())
    sim.step(80, False, False, [(ButtonType.setCruise, True)])
    assert sim.step(80, True, True) == 80
    sim.step(95, True, True, [(ButtonType.setCruise, True)])
    assert sim.step(95, True, True) == 80

  def test_press_then_disengage_does_not_carry_over(self):
    # a press that lands while openpilot is going down must not arm a later, unrelated long edge
    sim = CardSim(make_cp())
    sim.step(30, False, False)
    sim.step(30, True, False)
    sim.step(60, True, False, [(ButtonType.setCruise, True)])
    sim.step(70, False, False)
    assert sim.step(70, True, False) == 70  # steering only again (lkas): enabled edge -> init 70
    for _ in range(20):
      sim.step(90, True, False)
    # a longActive edge with no press of its own must not be credited to the stale one
    assert sim.step(90, True, True) == 70

  def test_other_brands_keep_upstream_behaviour(self):
    # without MADS-lite a longActive edge with enabled already high is always an override ending
    # (50 km/h: non-GWM brands floor the initial set speed at V_CRUISE_INITIAL = 40)
    sim = CardSim(make_cp(brand="toyota"))
    assert _lat_only_then_detent(sim, lat_kph=50) == 50

