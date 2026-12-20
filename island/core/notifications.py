"""Pure notification priority, DND suppression, battery/network alerts, and Bluetooth tracking."""

from __future__ import annotations

from dataclasses import dataclass

from .earbud_notice import NOTICE_SECONDS
from .earbud_notice import matches as matches_earbuds
from .models import HeadsetState, SystemStatus, ToastNotice
from .strings import LABELS as S


def should_show_toast(
    kind: str,
    dnd: bool,
    active_notice: ToastNotice | None,
    now: float,
) -> bool:
    """Apply DND suppression and notice preemption rules."""
    if dnd and kind not in ("Notice", "Focus"):
        return False
    if active_notice is not None and active_notice.until > now:
        if kind == "Toast" and active_notice.kind != "Toast":
            return False
        if active_notice.kind in ("Headset", "Disconnected") and kind in (
            "Network",
            "Volume",
            "Brightness",
            "Audio",
        ):
            return False
    return True


def create_toast(
    kind: str,
    title: str,
    detail: str,
    now: float,
    stay: float,
    dnd: bool,
    active_notice: ToastNotice | None,
) -> ToastNotice | None:
    if not should_show_toast(kind, dnd, active_notice, now):
        return active_notice
    return ToastNotice(
        kind=kind,
        title=title,
        detail=detail,
        start=now,
        until=now + stay,
    )


@dataclass
class SystemAlertTracker:
    """Derives network, VPN, and battery notifications from sequential SystemStatus snapshots."""

    previous: SystemStatus | None = None
    full_announced: bool = False

    def update(self, current: SystemStatus, network_enabled: bool) -> list[tuple[str, str, str]]:
        alerts: list[tuple[str, str, str]] = []
        old = self.previous
        self.previous = current

        if old is not None and network_enabled:
            if old.network != current.network:
                alerts.append(("Network", current.network[0], current.network[1]))
            if old.vpn != current.vpn:
                alerts.append(("Network", S["VPN" if current.vpn else "VPNoff"], ""))

        charge = current.charge
        if charge is None:
            self.full_announced = False
            return alerts

        plugged, pct = charge
        if not plugged or pct < 95:
            self.full_announced = False

        if plugged and pct == 100 and not self.full_announced:
            self.full_announced = True
            alerts.append(("Charge", S["Full"], "100%"))
        elif old is not None and old.charge is not None:
            was_plugged, prev_pct = old.charge
            if plugged != was_plugged:
                alerts.append(("Charge", S["Power" if plugged else "Battery"], f"{pct}%"))
            elif not plugged and any(prev_pct > threshold >= pct for threshold in (10, 20)):
                alerts.append(("Charge", S["Low"], f"{pct}%"))

        return alerts


@dataclass
class BluetoothTracker:
    """Tracks headset connectivity with 2-miss debounce and disconnect pause logic."""

    headset: HeadsetState | None = None
    misses: int = 0
    paused_source: str = ""
    earbuds_stay: float = NOTICE_SECONDS
    device_icon: str = ""

    def process(
        self,
        new: HeadsetState | None,
        is_playing: bool,
        track_key: str,
    ) -> tuple[bool, tuple[str, str, str, float] | None]:
        """Return (should_pause_media, optional_toast(kind, title, detail, stay))."""
        old = self.headset
        if old is not None and new is None:
            self.misses += 1
            if self.misses < 2:
                return False, None
            self.headset = None
            should_pause = False
            if is_playing:
                self.paused_source = track_key
                should_pause = True
            return should_pause, ("Disconnected", S["Disconnected"], old[0], 4.0)

        self.misses = 0
        self.headset = new
        if new is None:
            return False, None

        name, pct = new
        crossed_low = (
            old is not None
            and old[1] is not None
            and pct is not None
            and any(old[1] > threshold >= pct for threshold in (10, 20))
        )
        if old is None or old[0] != name or crossed_low:
            detail = S["Low"] if pct is not None and pct <= 20 else S["Connected"]
            stay = self.earbuds_stay if matches_earbuds(name) else 3.0
            return False, ("Headset", name, detail, stay)

        return False, None
