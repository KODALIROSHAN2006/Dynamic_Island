"""Windows system status, WMI brightness, Bluetooth battery AQS, geolocation, and thumbnails."""

from __future__ import annotations

import asyncio
import ctypes as ct
import re
from ctypes import wintypes as wt
from typing import Any

from ..core.models import HeadsetState, SystemStatus
from ..core.strings import LABELS as S

BATTERY_DEVPKEY = "{104EA319-6EE2-4701-BD47-8DDBF425BBE5} 2"
_GENERIC_BT_NAMES = frozenset(
    {"headphones", "speaker", "speakers", "headset", "bluetooth"}
)


def capability_active(capability: str) -> bool:
    try:
        import winreg
    except ImportError:
        return False

    root_path = (
        r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"
        + "\\"
        + capability
    )

    def walk(node: str, depth: int) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, node) as key:
                if depth:
                    for index in range(winreg.QueryInfoKey(key)[0]):
                        subkey = f"{node}\\{winreg.EnumKey(key, index)}"
                        if walk(subkey, depth - 1):
                            return True
                return (
                    bool(winreg.QueryValueEx(key, "LastUsedTimeStart")[0])
                    and not winreg.QueryValueEx(key, "LastUsedTimeStop")[0]
                )
        except OSError:
            return False

    return walk(root_path, 2)


def read_system_status() -> SystemStatus:
    import psutil
    from winrt.windows.networking.connectivity import NetworkInformation

    try:
        profile = NetworkInformation.get_internet_connection_profile()
    except (OSError, RuntimeError):
        profile = None
    network = (
        (
            S["WiFi"]
            if profile.is_wlan_connection_profile
            else S["Mobile"]
            if profile.is_wwan_connection_profile
            else S["Ethernet"],
            profile.profile_name,
        )
        if profile
        else (S["Offline"], "")
    )
    tunnels = tuple(
        name
        for name, info in psutil.net_if_stats().items()
        if info.isup
        and any(
            token in name.casefold()
            for token in ("vpn", "wireguard", "openvpn", "tap-", "wintun")
        )
    )
    battery = psutil.sensors_battery()
    charge = (bool(battery.power_plugged), round(battery.percent)) if battery else None
    return SystemStatus(
        network=network,
        vpn=tunnels,
        charge=charge,
        microphone=capability_active("microphone"),
        camera=capability_active("webcam"),
    )


class BrightnessController:
    """Thread-affine WMI brightness accessor (must be used from one dedicated COM worker)."""

    def __init__(self) -> None:
        self._service: Any = None

    def _connect(self) -> Any:
        if self._service is None:
            from comtypes.client import CreateObject

            self._service = CreateObject(
                "WbemScripting.SWbemLocator", dynamic=True
            ).ConnectServer(".", r"root\wmi")
        return self._service

    def query_or_set(self, level: int | None = None) -> int | None:
        try:
            service = self._connect()
            if level is not None:
                for target in service.ExecQuery(
                    "SELECT * FROM WmiMonitorBrightnessMethods WHERE Active=TRUE"
                ):
                    params = target.Methods_.Item(
                        "WmiSetBrightness"
                    ).InParameters.SpawnInstance_()
                    params.Properties_.Item("Timeout").Value = 0
                    params.Properties_.Item("Brightness").Value = max(
                        0, min(100, level)
                    )
                    target.ExecMethod_("WmiSetBrightness", params)

            return next(
                (
                    int(item.Properties_.Item("CurrentBrightness").Value)
                    for item in service.ExecQuery(
                        "SELECT * FROM WmiMonitorBrightness WHERE Active=TRUE"
                    )
                ),
                None,
            )
        except Exception:
            self._service = None
            return None


def match_headset(
    output_device: str,
    nodes: list[tuple[str, str, int | None]],
) -> HeadsetState | None:
    def clean(name: str) -> str:
        name = name.casefold().strip()
        name = re.sub(r"^(?:headphones|headset|speakers?|earphones)\s*\((.+)\)$", r"\1", name)
        name = re.sub(r"\s+(?:stereo|hands[- ]free(?:\s+ag\s+audio)?|a2dp)\s*$", "", name)
        return re.sub(r"[\W_]+", "", name)

    target = clean(output_device)
    if not target or target in _GENERIC_BT_NAMES:
        return None
    candidates: list[HeadsetState] = []
    for label, identity, level in nodes:
        key = clean(label)
        if not key or key in _GENERIC_BT_NAMES:
            continue
        if level is None and not any(
            marker in identity.upper() for marker in ("BTH", "BLUETOOTH")
        ):
            continue
        if key in target or (target and target in key):
            candidates.append((label, level))
    return max(
        candidates,
        key=lambda row: (clean(row[0]) == target, row[1] is not None, len(row[0])),
        default=None,
    )


def battery_for_active_headset(
    output_device: str, nodes: list[tuple[str, str, int | None]],
    containers: dict[str, str],
) -> HeadsetState | None:
    """Use a sibling battery only if it belongs to the same Bluetooth device."""
    direct = match_headset(output_device, nodes)
    if direct is None or direct[1] is not None:
        return direct
    name, _ = direct
    groups = {
        containers[identity] for label, identity, _ in nodes
        if label == name and identity in containers
        and any(key in identity.upper() for key in ("BTH", "BLUETOOTH"))
    }
    if len(groups) != 1:
        return direct
    group = next(iter(groups))
    values = {
        level for _, identity, level in nodes
        if level is not None and containers.get(identity) == group
    }
    return (name, next(iter(values))) if len(values) == 1 else direct


def headset_for_endpoint(
    output_device: str,
    endpoint_id: str,
    nodes: list[tuple[str, str, int | None]],
    containers: dict[str, str],
) -> HeadsetState | None:
    """Match the active endpoint's Windows device container before comparing labels."""
    output_id = endpoint_id.strip().casefold()
    groups = {
        containers[identity].strip("{}").casefold()
        for _, identity, _ in nodes
        if output_id and identity in containers
        and identity.casefold().startswith("swd\\mmdevapi\\")
        and identity.rsplit("\\", 1)[-1].casefold() == output_id
    }
    if len(groups) == 1:
        group = next(iter(groups))
        siblings = [
            node for node in nodes
            if node[1] in containers
            and containers[node[1]].strip("{}").casefold() == group
        ]
        bluetooth = [
            node for node in siblings
            if node[1].upper().startswith(("BTHENUM\\", "BTHLEDEVICE\\", "BTHHFENUM\\"))
        ]
        if bluetooth:
            match = battery_for_active_headset(output_device, bluetooth, containers)
            if match is not None:
                return match
            battery = {pct for _, _, pct in bluetooth if pct is not None}
            friendly = next(
                (label for label, ident, _ in bluetooth if ident.upper().startswith("BTHENUM\\DEV_")),
                output_device,
            )
            return friendly, next(iter(battery)) if len(battery) == 1 else None
        if len(siblings) > 1:
            return None
    return battery_for_active_headset(output_device, nodes, containers)


async def query_headset_async(output_device: str, endpoint_id: str = "") -> HeadsetState | None:
    from winrt.system import unbox_guid, unbox_uint8, unbox_uint16, unbox_uint32
    from winrt.windows.devices.enumeration import (
        DeviceInformation,
        DeviceInformationKind,
    )

    container_key = "System.Devices.ContainerId"
    nodes = await DeviceInformation.find_all_async_with_kind_aqs_filter_and_additional_properties(
        "System.Devices.Present:=System.StructuredQueryType.Boolean#True",
        [BATTERY_DEVPKEY, container_key],
        DeviceInformationKind.DEVICE,
    )
    rows: list[tuple[str, str, int | None]] = []
    containers: dict[str, str] = {}
    for node in nodes:
        if not node.name:
            continue
        pct: int | None = None
        if BATTERY_DEVPKEY in node.properties:
            raw = node.properties[BATTERY_DEVPKEY]
            for unbox in (unbox_uint8, unbox_uint16, unbox_uint32):
                try:
                    number = raw if isinstance(raw, int) else unbox(raw)
                    if isinstance(number, int) and 0 <= number <= 100:
                        pct = int(number)
                    break
                except (TypeError, OSError, ValueError):
                    continue
        if container_key in node.properties:
            raw_container = node.properties[container_key]
            try:
                guid = str(raw_container if hasattr(raw_container, "hex") else unbox_guid(raw_container))
                if guid not in ("00000000-0000-0000-0000-000000000000", "00000000-0000-0000-ffff-ffffffffffff"):
                    containers[node.id] = guid
            except (TypeError, OSError, ValueError):
                pass
        rows.append((node.name, node.id, pct))
    return headset_for_endpoint(output_device, endpoint_id, rows, containers)


async def windows_geolocation_async() -> tuple[float, float]:
    from winrt.windows.devices.geolocation import GeolocationAccessStatus, Geolocator

    locator = Geolocator()
    if await Geolocator.request_access_async() != GeolocationAccessStatus.ALLOWED:
        raise PermissionError("Windows location access denied")
    position = (
        await asyncio.wait_for(locator.get_geoposition_async(), 20.0)
    ).coordinate.point.position
    return float(position.latitude), float(position.longitude)


def windows_geolocation() -> tuple[float, float]:
    return asyncio.run(windows_geolocation_async())


def shell_thumbnail(path: str) -> Any:
    if not hasattr(ct, "windll"):
        return None
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
    from PySide6.QtGui import QImage

    class ImageFactory(IUnknown):
        _iid_ = GUID("{BCC18B79-BA16-442F-80C4-8A59C30C463B}")  # type: ignore[no-untyped-call]
        _methods_ = [
            COMMETHOD(
                [],
                HRESULT,
                "GetImage",
                (["in"], wt.SIZE, "size"),
                (["in"], wt.DWORD, "flags"),
                (["out"], ct.POINTER(wt.HBITMAP), "bitmap"),
            )
        ]

    factory: Any = ct.POINTER(ImageFactory)()
    hr = ct.windll.shell32.SHCreateItemFromParsingName(
        ct.c_wchar_p(path),
        None,
        ct.byref(ImageFactory._iid_),
        ct.byref(factory),
    )
    if hr:
        return None
    bitmap = factory.GetImage(wt.SIZE(112, 112), 0)
    try:
        image = QImage.fromHBITMAP(bitmap)
        return image.copy()
    finally:
        ct.windll.gdi32.DeleteObject(wt.HBITMAP(bitmap))
