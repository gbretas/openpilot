from types import SimpleNamespace
from typing import Any, cast

import numpy as np
from tinygrad.tensor import Tensor

from openpilot.cereal import log
from openpilot.common.realtime import DT_MDL
from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.controls.lib.desire_helper import DesireHelper, LANE_CHANGE_ABORT_TIME
from openpilot.selfdrive.modeld.constants import ModelConstants
from openpilot.selfdrive.modeld.modeld import ModelState

Desire = log.Desire
State = log.LaneChangeState
ABORT_FRAMES = round(LANE_CHANGE_ABORT_TIME / DT_MDL)


class Drive:
  """a driver with the blinker on for a side, nudging toward it when asked"""
  def __init__(self, left):
    self.left = left
    self.toward, self.back = (Desire.laneChangeLeft, Desire.laneChangeRight) if left else (Desire.laneChangeRight, Desire.laneChangeLeft)
    self.dh = DesireHelper()
    self.step()
    assert self.dh.lane_change_state == State.preLaneChange

  def step(self, n=1, target=False, other=False, nudge=False, blinker=True, lat=True, prob=1.):
    toward, away = ("left", "right") if self.left else ("right", "left")
    CS = SimpleNamespace(**{"vEgo": 25., f"{toward}Blinker": blinker, f"{away}Blinker": False, f"{toward}Blindspot": target, f"{away}Blindspot": other,
                            "steeringPressed": nudge, "steeringTorque": (1. if self.left else -1.) * nudge})
    for _ in range(n):
      self.dh.update(CS, lat, prob)
    return self.dh.lane_change_state, self.dh.desire


class TestDesireHelper(OpenpilotTestCase):
  def test_blindspot_blocks_the_start(self):
    for left in (True, False):
      with self.subTest(left=left):
        d = Drive(left)
        assert d.step(20, target=True, nudge=True) == (State.preLaneChange, Desire.none)
        assert d.step(other=True, nudge=True) == (State.laneChangeStarting, d.toward)

  def test_blindspot_of_the_target_lane_aborts(self):
    for left in (True, False):
      for started in (1, 20, 90):
        for blinker, end in ((True, State.preLaneChange), (False, State.off)):
          with self.subTest(left=left, started=started, blinker=blinker):
            d = Drive(left)
            assert d.step(started, nudge=True) == (State.laneChangeStarting, d.toward)
            # one frame of light is enough, and the way back is not cut short when it goes off
            assert d.step(target=True, blinker=blinker) == (State.laneChangeAborting, d.back)
            assert d.dh.lane_change_direction == (log.LaneChangeDirection.left if left else log.LaneChangeDirection.right)
            assert d.step(ABORT_FRAMES - 1, blinker=blinker, prob=0.) == (State.laneChangeAborting, d.back)
            assert d.step(blinker=blinker) == (end, Desire.none)

  def test_blindspot_of_the_other_lane_does_not_abort(self):
    for left in (True, False):
      with self.subTest(left=left):
        d = Drive(left)
        d.step(nudge=True)
        assert d.step(80, other=True) == (State.laneChangeStarting, d.toward)
        assert d.step(other=True, prob=0.) == (State.preLaneChange, Desire.none)

  def test_trying_again_takes_a_new_nudge(self):
    for left in (True, False):
      with self.subTest(left=left):
        d = Drive(left)
        d.step(5, nudge=True)
        d.step(nudge=True, target=True)
        # still pushing after the light goes off
        assert d.step(ABORT_FRAMES + 40, nudge=True) == (State.preLaneChange, Desire.none)
        d.step()
        assert d.step(nudge=True) == (State.laneChangeStarting, d.toward)

  def test_no_desire_without_lateral(self):
    # the brake, in every state
    for left in (True, False):
      for target in (True, False):
        with self.subTest(left=left, target=target):
          d = Drive(left)
          d.step(5, nudge=True)
          d.step(5, target=target)
          assert d.step(target=target, lat=False) == (State.off, Desire.none)
          # back on: it waits for a nudge again
          assert d.step(200, target=target) == (State.preLaneChange, Desire.none)

  def test_model_forgets_a_desire_that_ended(self):
    m = cast(Any, ModelState.__new__(ModelState))
    shape = (4, 1, ModelConstants.DESIRE_LEN)
    m.npy = {'tfm': np.zeros((2, 3, 3)), 'desire': np.zeros(ModelConstants.DESIRE_LEN), 'traffic_convention': np.zeros(2), 'action_t': np.zeros(2)}
    m.prev_desire = np.zeros(ModelConstants.DESIRE_LEN, dtype=np.float32)
    m.vision_input_names, m.state_pairs, m.output_slices, m.warp_inputs, m.chestnut = (), {}, {}, {}, False
    m.input_queues = {'state_desire_q': Tensor(np.zeros(shape, dtype=np.float32)).realize()}
    m.outputs = {}
    m.copy_inputs = lambda: None
    m.run_warp = lambda **_: None
    m.copy_outputs = lambda: Tensor(np.zeros((1, 1), dtype=np.float32))
    m.parser = SimpleNamespace(parse_outputs=lambda outs: outs)
    seen = []

    def run_model(output_buffers, state_desire_q, new_img):
      # the model shifts the pulse into its memory
      seen.append(np.concatenate([state_desire_q.numpy()[1:, 0], m.npy['desire'][None]]).argmax(1).tolist())
      m.input_queues['state_desire_q'] = Tensor(np.concatenate([state_desire_q.numpy()[1:], m.npy['desire'][None, None].astype(np.float32)])).realize()
    m.run_model = run_model

    left, right = Desire.laneChangeLeft, Desire.laneChangeRight
    for desire in (Desire.none, left, left, right, right, Desire.none, left, Desire.none):
      m.run({}, {}, {'desire_pulse': np.eye(ModelConstants.DESIRE_LEN, dtype=np.float32)[desire], 'traffic_convention': np.zeros(2), 'action_t': np.zeros(2)})
    assert seen == [[0, 0, 0, 0], [0, 0, 0, left], [0, 0, left, 0], [0, 0, 0, right], [0, 0, right, 0], [0, 0, 0, 0], [0, 0, 0, left], [0, 0, 0, 0]]
