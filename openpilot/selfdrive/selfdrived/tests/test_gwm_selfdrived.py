from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from opendbc.car import gen_empty_fingerprint
from opendbc.car.car_helpers import interfaces
from opendbc.car.gwm.values import CAR as GWM
from opendbc.car.structs import car
from opendbc.car.toyota.values import CAR as TOYOTA
from openpilot.cereal import log
import openpilot.cereal.messaging as messaging
from openpilot.common.realtime import DT_CTRL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.selfdrived.events import EVENTS, ET, EventName
from openpilot.selfdrive.selfdrived.gwm_alert_sound import SILENT_ALERT_TYPES
from openpilot.selfdrive.selfdrived.gwm_mismatch import MISMATCH_FRAMES
from openpilot.selfdrive.selfdrived.selfdrived import SelfdriveD
from openpilot.selfdrive.selfdrived.state import State

AudibleAlert = log.SelfdriveState.AudibleAlert
ButtonEvent = car.CarState.ButtonEvent
ButtonType = car.CarState.ButtonEvent.Type

PANDA_STATES_FRAMES = int(0.1 / DT_CTRL)

DETENT = {"buttonEnable": True, "buttons": (ButtonType.setCruise,)}
BRAKE = {"brakePressed": True}
STALK_UP = {"buttons": (ButtonType.cancel,)}


class Selfdrived:
  """selfdrived in a healthy system, with a panda that follows the same stalk and brake and reports every 0.1 s"""
  def __init__(self, platform=GWM.GWM_HAVAL_H6_MK4, panda_refuses=False):
    fingerprint = gen_empty_fingerprint()
    fingerprint[0].update({0xB5: 64, 0xC7: 8})  # not dashcam
    self.CP = interfaces[platform].get_params(platform, fingerprint, [], True, False, False)
    self.CP.pcmCruise = False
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

  def step(self, n=1, buttons=(), **cs):
    for _ in range(n):
      if cs.get("brakePressed") or ButtonType.cancel in buttons:
        self.panda_allowed = False
      elif cs.get("buttonEnable"):
        self.panda_allowed = not self.panda_refuses
      self.sm.frame += 1
      if self.sm.frame % PANDA_STATES_FRAMES == 0:
        msg = messaging.new_message('pandaStates', 1)
        safety = self.CP.safetyConfigs[0]
        msg.pandaStates[0] = {"controlsAllowed": self.panda_allowed, "safetyModel": safety.safetyModel, "safetyParam": safety.safetyParam}
        self.sm.data['pandaStates'] = msg.as_reader().pandaStates

      CS = car.CarState(**{"canValid": True, "vEgo": 20., "gearShifter": "drive", "cruiseState": {"available": True}, **cs})
      CS.buttonEvents = [ButtonEvent(type=t, pressed=p) for t in buttons for p in (True, False)]
      with mock.patch.object(messaging, "recv_one", return_value=SimpleNamespace(carState=CS)):
        self.sd.step()
      self.mismatched |= EventName.controlsMismatch in self.sd.events.names
    return self.sd.enabled

  @property
  def alert(self):
    ss = next(c.args[1].selfdriveState for c in reversed(self.pm.send.call_args_list) if c.args[0] == 'selfdriveState')
    return ss.alertType, ss.alertSound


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
    assert s.step(MISMATCH_FRAMES, **DETENT)
    assert not s.step()
    assert s.mismatched

  def test_replay_from_an_engaged_frame(self):
    s = Selfdrived()
    s.panda_allowed = s.sd.enabled = True
    s.sd.state_machine.state = State.enabled
    s.step(5)
    assert s.sd.state_machine.state == State.enabled

  def test_other_cars_keep_the_upstream_mismatch(self):
    s = Selfdrived(platform=TOYOTA.TOYOTA_COROLLA_TSS2, panda_refuses=True)
    s.step(PANDA_STATES_FRAMES)
    assert s.step(**DETENT)
    assert s.step(199)
    assert not s.step(2)


class TestGwmAlertSound(OpenpilotTestCase):
  def test_silent_on_the_stalk(self):
    s = Selfdrived()
    s.step(**DETENT)
    assert s.alert == ("buttonEnable/enable", AudibleAlert.none)
    s.step(100)
    s.step(**STALK_UP)
    assert s.alert == ("buttonCancel/userDisable", AudibleAlert.none)

  def test_anything_else_sounds(self):
    s = Selfdrived()
    s.step(**DETENT)
    s.step(100)
    s.step(**BRAKE)
    assert s.alert == ("pedalPressed/userDisable", AudibleAlert.disengage)
    s.step(500)
    s.step(**DETENT, doorOpen=True)
    assert s.alert == ("doorOpen/noEntry", AudibleAlert.refuse)

  def test_other_cars_keep_their_sounds(self):
    s = Selfdrived(platform=TOYOTA.TOYOTA_COROLLA_TSS2)
    s.step(**DETENT)
    assert s.alert == ("buttonEnable/enable", AudibleAlert.engage)

  def test_silent_types_exist(self):
    # they are matched by name
    for alert_type in SILENT_ALERT_TYPES:
      event, event_type = alert_type.split("/")
      assert event_type in EVENTS[EventName.schema.enumerants[event]]
      assert event_type != ET.NO_ENTRY
