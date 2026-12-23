from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from opendbc.car import gen_empty_fingerprint
from opendbc.car.car_helpers import interfaces
from opendbc.car.gwm.values import CAR as GWM, GwmSafetyFlags
from opendbc.car.structs import car
import openpilot.cereal.messaging as messaging
from openpilot.common.params import Params
from openpilot.common.realtime import DT_CTRL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.modeld.constants import ModelConstants
from openpilot.selfdrive.selfdrived.events import EventName
from openpilot.selfdrive.controls.controlsd import Controls
from openpilot.selfdrive.selfdrived.gwm_flex import DOUBLE_PULL_FRAMES
from openpilot.selfdrive.selfdrived.selfdrived import SelfdriveD
from openpilot.selfdrive.selfdrived.state import State

ButtonEvent = car.CarState.ButtonEvent
ButtonType = car.CarState.ButtonEvent.Type

PANDA_STATES_FRAMES = int(0.1 / DT_CTRL)

DETENT = {"buttonEnable": True, "buttons": (ButtonType.setCruise,)}
BRAKE = {"brakePressed": True}
STALK_UP = {"buttons": (ButtonType.cancel,)}

# flex engage: carstate leaves buttonEnable to selfdrived
FLEX_GENTLE = {"buttons": (ButtonType.lkas,)}
FLEX_DETENT = {"buttons": (ButtonType.setCruise,)}
FLEX_HELD = {"buttons": (ButtonType.resumeCruise,)}
OFF, LAT, ACC, BOTH = (False, False), (True, False), (False, True), (True, True)


def make_controls(CP):
  with mock.patch("openpilot.selfdrive.controls.controlsd.Params") as params:
    params.return_value.get.return_value = CP.to_bytes()
    controls = Controls()
  controls.pm = cast(Any, mock.Mock())
  return controls


class Selfdrived:
  """selfdrived in a healthy system, with a panda that follows the same stalk and brake and reports every 0.1 s"""
  def __init__(self, panda_refuses=False, flex=False, op_long=True):
    fingerprint = gen_empty_fingerprint()
    fingerprint[0].update({0xB5: 64, 0xC7: 8})  # not dashcam
    self.CP = interfaces[GWM.GWM_HAVAL_H6_MK4].get_params(GWM.GWM_HAVAL_H6_MK4, fingerprint, [], op_long, False, False)
    if flex:
      self.CP.safetyConfigs[0].safetyParam |= GwmSafetyFlags.FLEX_ENGAGE.value
    self.sd = sd = SelfdriveD(self.CP)
    sd.initialized = True
    sd.startup_event = None
    sd.rk = cast(Any, SimpleNamespace(lagging=False))
    self.pm = sd.pm = cast(Any, mock.Mock())

    self.sm = sm = cast(Any, sd.sm)
    sm.update = lambda _: None
    sm.all_checks = sm.all_alive = sm.all_freq_ok = lambda *_: True
    self._set('deviceState', freeSpacePercent=50)
    self._set('extrinsicsCalibration', calStatus='calibrated')
    self._set('controlsState', lateralControlState={'angleState': {}})

    self.panda_refuses = panda_refuses
    self.panda_allowed = False
    self.mismatched = False

  def _set(self, service, **kwargs):
    msg = messaging.new_message(service)
    setattr(msg, service, kwargs)
    self.sm.data[service] = getattr(msg.as_reader(), service)

  def step(self, n=1, buttons=(), events=(), **cs):
    for _ in range(n):
      if cs.get("brakePressed") or ButtonType.cancel in buttons:
        self.panda_allowed = False
      elif cs.get("buttonEnable") or ButtonType.lkas in buttons or ButtonType.setCruise in buttons:
        self.panda_allowed = not self.panda_refuses
      self.sm.frame += 1
      if self.sm.frame % PANDA_STATES_FRAMES == 0:
        msg = messaging.new_message('pandaStates', 1)
        safety = self.CP.safetyConfigs[0]
        msg.pandaStates[0] = {"controlsAllowed": self.panda_allowed, "safetyModel": safety.safetyModel, "safetyParam": safety.safetyParam}
        self.sm.data['pandaStates'] = msg.as_reader().pandaStates

      CS = car.CarState(**{"canValid": True, "vEgo": 20., "gearShifter": "drive", "cruiseState": {"available": True}, **cs})
      CS.buttonEvents = [*events, *(ButtonEvent(type=t, pressed=p) for t in buttons for p in (True, False))]
      with mock.patch.object(messaging, "recv_one", return_value=SimpleNamespace(carState=CS)):
        self.sd.step()
      self.mismatched |= EventName.controlsMismatch in self.sd.events.names
    return self.sd.enabled

  def sent(self, service):
    return next(getattr(c.args[1], service) for c in reversed(self.pm.send.call_args_list) if c.args[0] == service)

  def pull(self, gesture, **cs):
    """what is on after a flex gesture: (steering, ACC)"""
    self.step(**gesture, **cs)
    return self.on

  @property
  def on(self):
    flex = self.sent('gwmState')
    return (flex.lat, flex.long) if self.sd.enabled else OFF


class TestGwmSelfdrived(OpenpilotTestCase):
  def test_brake_and_stalk_up_end_everything(self):
    for off in (BRAKE, STALK_UP):
      for state in ({}, {"standstill": True, "vEgo": 0.}, {"gasPressed": True}):
        with self.subTest(off=off, state=state):
          s = Selfdrived()
          assert s.step(**DETENT)
          assert s.step(100, **state)
          assert not s.step(**state, **off)
          assert not s.step(20, **state, **off)
          assert not s.step(500, **state)
          assert not s.mismatched

  def test_brake_blocks_the_engage(self):
    s = Selfdrived()
    s.step(5, **BRAKE)
    assert not s.step(**DETENT, **BRAKE)
    assert not s.step(100)

  def test_only_the_detent_engages(self):
    s = Selfdrived()
    for button in ButtonEvent.Type.schema.enumerants:
      assert not s.step(5, buttons=(button,)), button

  def test_engage_the_panda_refused(self):
    s = Selfdrived(panda_refuses=True)
    s.step(PANDA_STATES_FRAMES)
    assert s.step(**DETENT)
    assert not s.step(200)
    assert s.mismatched

  def test_replay_from_an_engaged_frame(self):
    s = Selfdrived()
    s.panda_allowed = s.sd.enabled = True
    s.sd.state_machine.state = State.enabled
    s.step(5)
    assert s.sd.state_machine.state == State.enabled


  def test_distance_buttons_leave_the_personality_alone(self):
    farther, closer = ButtonType.gapAdjustCruise, ButtonType.altButton2
    for flex in (False, True):
      with self.subTest(flex=flex):
        s = Selfdrived(flex=flex)
        distances = []
        for button in (None, farther, farther, farther, closer, closer, closer, closer, farther):
          s.step(buttons=(button,) if button is not None else ())
          distances.append(s.sent('gwmState').followDistance)
          assert s.sent('selfdriveState').personality == "standard"
        assert distances == [2, 3, 4, 4, 3, 2, 1, 1, 2]  # no wrap

  def test_autospeed_is_on_until_switched_off(self):
    params = Params()
    for value in (None, False, True):
      with self.subTest(value=value):
        if value is None:
          params.remove("H6Autospeed")
        else:
          params.put_bool("H6Autospeed", value, block=True)
        s = Selfdrived()
        s.step()
        assert s.sent('gwmState').autospeed == (value is not False)

  def test_follow_distance_goes_to_the_one_on_the_cluster(self):
    s = Selfdrived()
    CI = interfaces[s.CP.carFingerprint](s.CP)
    controls = make_controls(s.CP)
    for dash in (1, 4, 3, 0, 2):  # 0: none shown, keeps the last
      expected = dash or s.sd.gwm_follow_distance
      CI.pcm_follow_distance = dash
      for _ in range(100):
        s.step(events=CI.distance_sync_events())
        controls.sm.data['gwmState'] = s.sent('gwmState').as_reader()
        controls.publish(*controls.state_control())
        CI.distance_bars = controls.pm.send.call_args_list[-1].args[1].carControl.hudControl.leadDistanceBars
      assert CI.distance_bars == s.sd.gwm_follow_distance == expected


class TestGwmFlex(OpenpilotTestCase):
  # every way to turn something on: (openpilot longitudinal, gestures 0.5 s apart, what they leave on)
  ENGAGES = [(True, (FLEX_GENTLE,), LAT), (True, (FLEX_DETENT,), ACC), (True, (FLEX_DETENT, FLEX_DETENT), BOTH),
             (True, (FLEX_GENTLE, FLEX_DETENT), BOTH), (True, (FLEX_DETENT, FLEX_GENTLE), LAT),
             (True, (FLEX_DETENT, FLEX_DETENT, FLEX_GENTLE), LAT), (True, (FLEX_DETENT, FLEX_DETENT, FLEX_DETENT), BOTH),
             (False, (FLEX_GENTLE,), LAT), (False, (FLEX_DETENT,), OFF), (False, (FLEX_DETENT, FLEX_DETENT), BOTH)]

  def _engaged(self, op_long, gestures):
    s = Selfdrived(flex=True, op_long=op_long)
    s.step()
    for gesture in gestures:
      s.pull(gesture)
      s.step(DOUBLE_PULL_FRAMES // 2)
    return s

  def test_gestures(self):
    for op_long, gestures, on in self.ENGAGES:
      with self.subTest(op_long=op_long, gestures=gestures):
        s = self._engaged(op_long, gestures)
        assert s.on == on
        s.step(500)
        assert s.on == on
        assert not s.mismatched
        # what is left to the driver shows as an override
        assert s.sd.state_machine.state == {OFF: State.disabled, BOTH: State.enabled}.get(on, State.overriding)

  def test_brake_and_stalk_up_end_everything(self):
    for op_long, gestures, on in self.ENGAGES:
      for off in (BRAKE, STALK_UP):
        for state in ({}, {"standstill": True, "vEgo": 0.}, {"gasPressed": True}):
          with self.subTest(op_long=op_long, gestures=gestures, off=off, state=state):
            s = self._engaged(op_long, gestures)
            s.step(100, **state)
            assert s.on == on
            assert not s.step(**state, **off)
            assert not s.step(20, **state, **off)
            assert not s.step(500, **state)
            assert not s.mismatched

  def test_brake_blocks_every_gesture(self):
    s = Selfdrived(flex=True)
    s.step(5, **BRAKE)
    for gesture in (FLEX_GENTLE, FLEX_DETENT, FLEX_DETENT, FLEX_HELD):
      assert s.pull(gesture, **BRAKE) == OFF
    assert not s.step(100)

  def test_two_slow_detents_are_only_the_acc(self):
    s = Selfdrived(flex=True)
    assert s.pull(FLEX_DETENT) == ACC
    s.step(DOUBLE_PULL_FRAMES)
    assert s.pull(FLEX_DETENT) == ACC

  def test_held_detent_brings_back_what_was_on(self):
    for op_long, gestures, on in self.ENGAGES:
      with self.subTest(op_long=op_long, gestures=gestures):
        s = self._engaged(op_long, gestures)
        s.step(**BRAKE)
        s.step(500)
        s.pull(FLEX_DETENT)
        s.step(80)
        assert s.pull(FLEX_HELD) == on

  def test_held_detent_drops_nothing(self):
    s = self._engaged(True, (FLEX_GENTLE,))
    s.step(**BRAKE)
    s.step(500)
    s.pull(FLEX_GENTLE)
    assert s.pull(FLEX_DETENT) == BOTH
    s.step(80)
    assert s.pull(FLEX_HELD) == BOTH

  def test_a_held_detent_does_not_engage_again(self):
    # its own engage ended half way through the pull
    for before in ((), (FLEX_GENTLE, FLEX_DETENT)):
      for fault in ({"canValid": False}, {"accFaulted": True}):
        with self.subTest(before=before, fault=fault):
          s = self._engaged(True, before)
          s.step(**BRAKE)
          s.step(100)
          assert s.pull(FLEX_DETENT) == ACC
          s.step(50)
          s.step(5, **fault)
          s.step(25)
          assert s.pull(FLEX_HELD) == OFF
          assert not s.step(100)
          s.pull(FLEX_DETENT)
          s.step(80)
          assert s.pull(FLEX_HELD) == ACC  # a new pull does

  def test_two_detents_around_a_disengage_are_no_double_pull(self):
    for op_long, on in ((True, ACC), (False, OFF)):
      for off in (BRAKE, STALK_UP):
        with self.subTest(op_long=op_long, off=off):
          s = Selfdrived(flex=True, op_long=op_long)
          assert s.pull(FLEX_DETENT) == on
          s.step(30)
          assert not s.step(**off)
          s.step(30)
          assert s.pull(FLEX_DETENT) == on

  def test_a_late_car_state_is_no_second_pull(self):
    for op_long, on in ((True, ACC), (False, OFF)):
      with self.subTest(op_long=op_long):
        s = Selfdrived(flex=True, op_long=op_long)
        assert s.pull(FLEX_DETENT) == on
        with mock.patch.object(messaging, "recv_one", return_value=None):
          s.sd.step()
        assert s.on == on

  def test_nothing_starts_at_a_stop(self):
    s = Selfdrived(flex=True)
    assert s.pull(FLEX_GENTLE, standstill=True, vEgo=0.) == OFF

  def test_the_brake_module_refusing_the_acc(self):
    # only the ACC waits, with an alert, and the brake and any UP still end everything
    refused = {"carFaultedNonCritical": True}
    for flex, op_long, gestures, on in ((False, True, (DETENT,), None), (False, False, (DETENT,), None), *((True, *engage) for engage in self.ENGAGES)):
      acc = op_long and (on is None or on[1])
      for off in (BRAKE, STALK_UP):
        with self.subTest(flex=flex, op_long=op_long, gestures=gestures, off=off):
          s = Selfdrived(flex=flex, op_long=op_long)
          s.step()
          for gesture in gestures:
            s.step(**gesture)
            s.step(DOUBLE_PULL_FRAMES // 2)
          enabled = s.sd.enabled
          s.step(500, **refused)
          assert s.sd.enabled == enabled and (on is None or s.on == on)
          events = s.sent('onroadEvents')
          assert any(e.name == "brakeUnavailable" and e.overrideLongitudinal for e in events) == acc
          assert (s.sent('selfdriveState').alertType == "brakeUnavailable/overrideLongitudinal") == acc
          s.step(2)
          assert s.sd.enabled == enabled
          assert not any(e.name == "brakeUnavailable" for e in s.sent('onroadEvents'))
          s.step(100, **refused)
          assert not s.step(**refused, **off)
          assert not s.step(200, **refused)
          assert not s.step(500)
          assert not s.mismatched

  def test_a_sharp_curve_ahead_warns_in_every_mode(self):
    def curve_ahead(s, radius):
      # at 30 m/s, from 90 m on
      t = ModelConstants.T_IDXS
      s._set('modelV2', position={"t": t, "x": [30. * i for i in t]}, velocity={"x": [30.] * len(t)},
             orientationRate={"z": [30. / radius * (i > 3.) for i in t]})
      s.sm.updated['modelV2'] = True

    for flex, op_long, gestures, _ in ((False, True, (DETENT,), None), (False, False, (DETENT,), None), *((True, *engage) for engage in self.ENGAGES)):
      with self.subTest(flex=flex, op_long=op_long, gestures=gestures):
        s = Selfdrived(flex=flex, op_long=op_long)
        s.step()
        for gesture in gestures:
          s.step(**gesture, vEgo=30.)
          s.step(DOUBLE_PULL_FRAMES // 2, vEgo=30.)
        enabled = s.sd.enabled
        for radius, frames, sharp in ((400., 100, False), (200., 3, False), (-200., 1, True), (400., 1, False)):
          curve_ahead(s, radius)
          assert s.step(frames, vEgo=30.) == enabled
          assert (EventName.sharpCurve in s.sd.events.names) == sharp
          if sharp:
            assert (s.sent('selfdriveState').alertType == "sharpCurve/warning") == enabled
        curve_ahead(s, 200.)
        s.step(100, vEgo=15.)  # slow enough already
        assert EventName.sharpCurve not in s.sd.events.names

  def test_a_car_in_the_blindspot_during_a_lane_change_warns_in_every_mode(self):
    for flex, op_long, gestures, _ in ((False, True, (DETENT,), None), (False, False, (DETENT,), None), *((True, *engage) for engage in self.ENGAGES)):
      for direction in ("left", "right"):
        with self.subTest(flex=flex, op_long=op_long, gestures=gestures, direction=direction):
          s = Selfdrived(flex=flex, op_long=op_long)
          s.step()
          for gesture in gestures:
            s.step(**gesture, vEgo=30.)
            s.step(DOUBLE_PULL_FRAMES // 2, vEgo=30.)
          enabled = s.sd.enabled
          for state, lit, event in (("off", False, None), ("preLaneChange", False, f"preLaneChange{direction.capitalize()}"),
                                    ("laneChangeStarting", False, "laneChange"), ("laneChangeAborting", True, "laneChangeAborted"),
                                    ("preLaneChange", True, "laneChangeBlocked")):
            s._set('modelV2', meta={"laneChangeState": state, "laneChangeDirection": direction})
            blindspot = {f"{direction}Blindspot": lit}
            assert s.step(vEgo=30., **blindspot) == enabled
            names = [str(e.name) for e in s.sent('onroadEvents') if "aneChange" in str(e.name)]
            assert names == ([event] if event else [])
            if event == "laneChangeAborted" and enabled:
              ss = s.sent('selfdriveState')
              assert (ss.alertType, ss.alertStatus, ss.alertSound) == ("laneChangeAborted/warning", "critical", "warningSoft")
          if enabled:
            # it stays on the screen over the usual blindspot message
            s.step(100, vEgo=30., **blindspot)
            assert s.sent('selfdriveState').alertType == "laneChangeAborted/warning"
            # and the brake still cuts everything
            assert not s.step(vEgo=30., **BRAKE, **blindspot)

  def test_controlsd_leaves_the_rest_to_the_driver(self):
    for on in (OFF, LAT, ACC, BOTH):
      with self.subTest(on=on):
        controls = make_controls(Selfdrived(flex=True).CP)
        for service, values in (('selfdriveState', {"enabled": True, "active": True}), ('gwmState', dict(zip(("lat", "long"), on, strict=True))),
                                ('carState', {"vEgo": 20.})):
          msg = messaging.new_message(service)
          setattr(msg, service, values)
          controls.sm.data[service] = getattr(msg.as_reader(), service)
        CC, _ = controls.state_control()
        assert (CC.latActive, CC.longActive) == on
        # the brake module refuses the ACC
        msg = messaging.new_message('onroadEvents', 1)
        msg.onroadEvents[0] = {"name": "brakeUnavailable", "overrideLongitudinal": True}
        controls.sm.data['onroadEvents'] = msg.as_reader().onroadEvents
        CC, _ = controls.state_control()
        assert (CC.latActive, CC.longActive) == (on[0], False)
