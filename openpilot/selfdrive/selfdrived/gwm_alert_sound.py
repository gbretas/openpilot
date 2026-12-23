from openpilot.cereal import log
from openpilot.selfdrive.selfdrived.events import Alert

AudibleAlert = log.SelfdriveState.AudibleAlert

# what the driver just did on the stalk, and an advisory
SILENT_ALERT_TYPES = ("buttonEnable/enable", "buttonCancel/userDisable", "steerSaturated/warning")


def gwm_alert_sound(alert: Alert):
  return AudibleAlert.none if alert.alert_type in SILENT_ALERT_TYPES else alert.audible_alert
