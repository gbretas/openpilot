from unittest import mock

import raylib_nb as rl

from opendbc.car.gwm.values import CAR as GWM
from opendbc.car.structs import car
from openpilot.cereal import custom, log
from openpilot.common.test import OpenpilotTestCase

MK4 = car.CarParams(carFingerprint=GWM.GWM_HAVAL_H6_MK4)
MK3 = car.CarParams(carFingerprint=GWM.GWM_HAVAL_H6)


class _SM(dict):
  frame = 0

  def __init__(self):
    super().__init__(carState=car.CarState.new_message(), selfdriveState=log.SelfdriveState.new_message(),
                     gwmState=custom.GwmState.new_message(followDistance=2))
    self.recv_frame = dict.fromkeys(self, 1)


class TestHudSetSpeed(OpenpilotTestCase):
  def _shown(self, CP, steps, alert=False, personality=None, follow_distance=2):
    """The texts on screen after `steps`: (set speed in kph, engaged, seconds)"""
    from openpilot.selfdrive.ui.mici.onroad import hud_renderer as hud
    from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus

    sm = _SM()
    texts: dict[str, float] = {}
    clock = 100.
    with mock.patch.multiple(ui_state, sm=sm, CP=CP, status=UIStatus.DISENGAGED, is_metric=True, _started_frame=0), \
         mock.patch.multiple(hud.gui_app, font=mock.Mock(), texture=mock.Mock()), \
         mock.patch.multiple(hud, TorqueBar=mock.Mock(), glow_highlight_texture=mock.Mock(),
                             _draw_text=lambda font, text, pos, size, alpha, clip: texts.__setitem__(text, alpha)), \
         mock.patch.object(rl, "get_time", lambda: clock):
      renderer = hud.HudRenderer()
      renderer._draw_model_source = mock.Mock()
      renderer.set_can_draw_top_icons(not alert)
      for i, (kph, engaged, seconds) in enumerate(steps):
        for _ in range(int(seconds * hud.gui_app.target_fps)):
          clock += 1 / hud.gui_app.target_fps
          sm.frame += 1
          sm['carState'].vCruiseCluster = float(kph)
          sm['selfdriveState'].enabled = engaged
          if personality is not None and i == len(steps) - 1:
            sm['selfdriveState'].personality = personality
          if i == len(steps) - 1:
            sm['gwmState'].followDistance = follow_distance
          ui_state.status = UIStatus.ENGAGED if engaged else UIStatus.DISENGAGED
          texts.clear()
          renderer._update_state()
          renderer._render(rl.Rectangle(0, 0, 536, 240))
    return {text for text, alpha in texts.items() if alpha > 0.9}

  def test_mk4_always_shows_it(self):
    before, engaged, after = (255, False, 5), (80, True, 5), (80, False, 5)
    assert self._shown(MK4, [before]) == {"–", "MAX"}
    assert self._shown(MK4, [before, engaged]) == {"80", "MAX"}
    assert self._shown(MK4, [before, engaged, after]) == {"80", "MAX"}

  def test_mk4_makes_room_for_alerts_and_personality(self):
    assert self._shown(MK4, [(80, True, 5)], alert=True) == set()
    relaxed = log.LongitudinalPersonality.relaxed
    assert self._shown(MK4, [(80, True, 5), (80, True, 1)], personality=relaxed) == {"relaxed", "driving personality"}
    assert self._shown(MK4, [(80, True, 5), (80, True, 5)], personality=relaxed) == {"80", "MAX"}

  def test_mk4_flashes_a_new_follow_distance(self):
    assert self._shown(MK4, [(80, True, 5), (80, True, 1)], follow_distance=4) == {"4/4", "follow distance"}
    assert self._shown(MK4, [(80, True, 5), (80, True, 5)], follow_distance=4) == {"80", "MAX"}
    assert self._shown(MK4, [(80, True, 5), (80, True, 1)], follow_distance=0) == {"80", "MAX"}  # none yet, on the next drive

  def test_other_cars_flash_it(self):
    for CP in (MK3, None):
      assert self._shown(CP, [(255, False, 5)]) == set()
      assert self._shown(CP, [(255, False, 5), (80, True, 1)]) == {"80", "MAX"}
      assert self._shown(CP, [(255, False, 5), (80, True, 5)]) == set()
      assert self._shown(CP, [(255, False, 5), (80, True, 1), (80, False, 5)]) == set()
