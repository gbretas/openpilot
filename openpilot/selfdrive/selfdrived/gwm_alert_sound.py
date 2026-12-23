"""H6 MK4: no sound for what the driver just did on the stalk, nor for the advisory "turn exceeds limit"."""
from openpilot.cereal import log

AudibleAlert = log.SelfdriveState.AudibleAlert

SILENT_ALERT_TYPES = frozenset({
  "buttonEnable/enable",
  "buttonCancel/userDisable",
  "steerSaturated/warning",
})


def gwm_alert_sound(alert_type: str, sound):
  if alert_type in SILENT_ALERT_TYPES:
    return AudibleAlert.none
  return sound
