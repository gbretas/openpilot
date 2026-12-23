from types import SimpleNamespace

from opendbc.car.structs import car
from openpilot.cereal import log
from openpilot.common.realtime import DT_CTRL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.selfdrived.events import Events, EventName
from openpilot.selfdrive.selfdrived.mads_h6 import MISMATCH_FRAMES, ButtonType, H6Mads, MadsSelfdrived
from openpilot.selfdrive.selfdrived.state import StateMachine

SafetyModel = car.CarParams.SafetyModel
State = log.SelfdriveState.OpenpilotState


def _panda(controls_allowed, safety_model=SafetyModel.gwm):
  return SimpleNamespace(controlsAllowed=controls_allowed, safetyModel=safety_model)


def _run(m, panda_states, frames, engaged=True):
  for _ in range(frames):
    m.data_sample(panda_states, engaged)


class _Pm:
  def __init__(self):
    self.sent = []

  def send(self, name, msg):
    self.sent.append((name, msg))


class TestMadsSelfdrived(OpenpilotTestCase):
  """MadsSelfdrived with the real events and state machine, one step per selfdrived frame."""

  def setUp(self):
    super().setUp()
    self.pm = _Pm()
    self.m = MadsSelfdrived(pm=self.pm)
    self.sm = StateMachine()
    self.enabled = False

  def _step(self, *extra, acc=False, lkas=False, panda_allows=True):
    # `extra`: what selfdrived and car_events add on their own (buttonEnable comes from car_events on a setCruise)
    CS = car.CarState(buttonEnable=acc)
    if lkas:
      CS.buttonEvents = [car.CarState.ButtonEvent(type=ButtonType.lkas, pressed=True)]
    events = Events()
    for e in (*extra, *((EventName.buttonEnable,) if acc else ())):
      events.add(e)
    self.m.add_events(events, CS, [_panda(panda_allows)], self.enabled)
    self.enabled, _ = self.sm.update(events)
    self.m.end_frame(self.enabled)
    return self.sm.state

  def test_detent_engages_steering_and_acc(self):
    self.assertEqual(State.enabled, self._step(acc=True))
    self.assertEqual(State.enabled, self._step())

  def test_steering_only_holds_longitudinal_from_the_first_frame(self):
    self.assertEqual(State.overriding, self._step(lkas=True))
    for _ in range(5):
      self.assertEqual(State.overriding, self._step())

  def test_the_last_gesture_decides_acc(self):
    self._step(acc=True)
    for _ in range(2):
      self.assertEqual(State.overriding, self._step(lkas=True))
      self.assertEqual(State.enabled, self._step(acc=True))

  def test_brake_and_stalk_up_end_everything(self):
    for off in (EventName.pedalPressed, EventName.buttonCancel):
      for engage in ({"acc": True}, {"lkas": True}):
        with self.subTest(off=off, engage=engage):
          self._step(**engage)
          self.assertTrue(self.enabled)
          self.assertEqual(State.disabled, self._step(off))
          self.assertEqual(State.disabled, self._step())  # the release alone brings nothing back
          self.assertFalse(self.m.mads.long_enabled)

  def test_no_engage_while_braking_or_locked_out(self):
    for block in (EventName.pedalPressed, EventName.tooDistracted):
      for engage in ({"acc": True}, {"lkas": True}):
        with self.subTest(block=block, engage=engage):
          self.assertEqual(State.disabled, self._step(block, **engage))
          self.assertEqual(State.disabled, self._step())

  def test_mismatch_disengages(self):
    self._step(acc=True)
    for _ in range(MISMATCH_FRAMES):
      self.assertTrue(self.enabled)
      self._step(panda_allows=False)
    self.assertFalse(self.enabled)
    name, msg = self.pm.sent[-1]
    self.assertEqual("madsState", name)
    self.assertTrue(msg.madsState.mismatch)  # logged before the reset clears it
    self.assertEqual(MISMATCH_FRAMES, msg.madsState.mismatchFrames)
    self.assertFalse(self.m.mads.mismatch)

  def test_log_tells_steering_only_from_both(self):
    self._step(acc=True)
    self.assertTrue(self.pm.sent[-1][1].madsState.longEnabled)
    self._step(lkas=True)
    self.assertFalse(self.pm.sent[-1][1].madsState.longEnabled)


class TestMismatch(OpenpilotTestCase):
  def test_mismatch_trips_after_half_a_second(self):
    m = H6Mads()
    _run(m, [_panda(False)], MISMATCH_FRAMES - 1)
    assert not m.mismatch
    m.data_sample([_panda(False)], True)
    assert m.mismatch

  def test_mismatch_tolerates_panda_state_skew(self):
    # pandaStates is a 10 Hz socket: a stale pre-arm sample for a few frames must not trip
    m = H6Mads()
    _run(m, [_panda(False)], 20)
    assert not m.mismatch
    _run(m, [_panda(True)], 5)
    assert not m.mismatch
    assert m.mismatch_counter == 0

  def test_mismatch_counter_resets_when_panda_agrees(self):
    m = H6Mads()
    _run(m, [_panda(False)], MISMATCH_FRAMES - 1)
    m.data_sample([_panda(True)], True)
    assert m.mismatch_counter == 0
    _run(m, [_panda(False)], MISMATCH_FRAMES - 1)
    assert not m.mismatch

  def test_no_mismatch_while_disengaged(self):
    m = H6Mads()
    _run(m, [_panda(False)], MISMATCH_FRAMES * 3, engaged=False)
    assert not m.mismatch
    assert m.mismatch_counter == 0

  def test_mismatch_ignores_silent_pandas(self):
    # nothing is expected to allow controls in silent/noOutput, so this is not a disagreement
    m = H6Mads()
    _run(m, [_panda(False, SafetyModel.silent), _panda(False, SafetyModel.noOutput)], MISMATCH_FRAMES * 2)
    assert not m.mismatch

  def test_mismatch_when_any_panda_allows(self):
    m = H6Mads()
    _run(m, [_panda(False, SafetyModel.silent), _panda(True)], MISMATCH_FRAMES * 2)
    assert not m.mismatch

  def test_mismatch_latches_until_disengage(self):
    m = H6Mads()
    _run(m, [_panda(False)], MISMATCH_FRAMES)
    assert m.mismatch
    _run(m, [_panda(True)], 10)
    assert m.mismatch  # IMMEDIATE_DISABLE lands within a frame; do not un-flag on a late agreement
    m.data_sample([_panda(True)], False)
    assert not m.mismatch

  def test_reset_clears_mismatch(self):
    m = H6Mads()
    _run(m, [_panda(False)], MISMATCH_FRAMES)
    assert m.mismatch
    m.reset()
    assert not m.mismatch
    assert m.mismatch_counter == 0

  def test_route_000000fd_phantom_engage_is_caught(self):
    # 1.4 s engaged with controls_allowed=0 the whole time: upstream's 200-frame counter never reached its threshold
    m = H6Mads()
    frames = int(1.4 / DT_CTRL)
    assert frames < 200
    _run(m, [_panda(False)], frames)
    assert m.mismatch
