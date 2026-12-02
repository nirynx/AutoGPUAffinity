from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import json
import logging
import os
import time
import winreg
from dataclasses import asdict, dataclass
from typing import Callable

LOG_WIN32 = logging.getLogger("WIN32")

# SetupAPI / CfgMgr32 constants
DIGCF_PRESENT = 0x00000002
DIGCF_ALLCLASSES = 0x00000004

DIF_PROPERTYCHANGE = 0x00000012
DICS_ENABLE = 0x00000001
DICS_DISABLE = 0x00000002
DICS_FLAG_GLOBAL = 0x00000001

SPDRP_DEVICEDESC = 0x00000000
SPDRP_HARDWAREID = 0x00000001
SPDRP_DRIVER = 0x00000009
SPDRP_MFG = 0x0000000B
SPDRP_FRIENDLYNAME = 0x0000000C

DN_STARTED = 0x00000008
DN_HAS_PROBLEM = 0x00000400
CR_SUCCESS = 0x00000000

INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
ERROR_INSUFFICIENT_BUFFER = 122
ERROR_NO_MORE_ITEMS = 259

# GetLogicalProcessorInformationEx constants
RelationProcessorCore = 0

# Console constants
STD_OUTPUT_HANDLE = -11
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


# {4d36e968-e325-11ce-bfc1-08002be10318}
GUID_DEVCLASS_DISPLAY = GUID(
    0x4D36E968,
    0xE325,
    0x11CE,
    (ctypes.c_ubyte * 8)(0xBF, 0xC1, 0x08, 0x00, 0x2B, 0xE1, 0x03, 0x18),
)


class SP_DEVINFO_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("ClassGuid", GUID),
        ("DevInst", wintypes.DWORD),
        ("Reserved", ctypes.c_void_p),
    ]


class SP_CLASSINSTALL_HEADER(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("InstallFunction", wintypes.DWORD),
    ]


class SP_PROPCHANGE_PARAMS(ctypes.Structure):
    _fields_ = [
        ("ClassInstallHeader", SP_CLASSINSTALL_HEADER),
        ("StateChange", wintypes.DWORD),
        ("Scope", wintypes.DWORD),
        ("HwProfile", wintypes.DWORD),
    ]


class GROUP_AFFINITY(ctypes.Structure):
    _fields_ = [
        ("Mask", ctypes.c_size_t),
        ("Group", wintypes.WORD),
        ("Reserved", wintypes.WORD * 3),
    ]


class PROCESSOR_RELATIONSHIP(ctypes.Structure):
    _fields_ = [
        ("Flags", ctypes.c_ubyte),
        ("EfficiencyClass", ctypes.c_ubyte),
        ("Reserved", ctypes.c_ubyte * 20),
        ("GroupCount", wintypes.WORD),
        ("GroupMask", GROUP_AFFINITY * 1),
    ]


class SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX(ctypes.Structure):
    _fields_ = [
        ("Relationship", ctypes.c_int),
        ("Size", wintypes.DWORD),
        ("Processor", PROCESSOR_RELATIONSHIP),
    ]


_setupapi = ctypes.WinDLL("setupapi", use_last_error=True)
_cfgmgr32 = ctypes.WinDLL("cfgmgr32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_shell32 = ctypes.WinDLL("shell32", use_last_error=True)

_setupapi.SetupDiGetClassDevsW.argtypes = [
    ctypes.POINTER(GUID),
    wintypes.LPCWSTR,
    wintypes.HWND,
    wintypes.DWORD,
]
_setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p

_setupapi.SetupDiCreateDeviceInfoList.argtypes = [
    ctypes.POINTER(GUID),
    wintypes.HWND,
]
_setupapi.SetupDiCreateDeviceInfoList.restype = ctypes.c_void_p

_setupapi.SetupDiOpenDeviceInfoW.argtypes = [
    ctypes.c_void_p,
    wintypes.LPCWSTR,
    wintypes.HWND,
    wintypes.DWORD,
    ctypes.POINTER(SP_DEVINFO_DATA),
]
_setupapi.SetupDiOpenDeviceInfoW.restype = wintypes.BOOL

_setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
_setupapi.SetupDiDestroyDeviceInfoList.restype = wintypes.BOOL

_setupapi.SetupDiEnumDeviceInfo.argtypes = [
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(SP_DEVINFO_DATA),
]
_setupapi.SetupDiEnumDeviceInfo.restype = wintypes.BOOL

_setupapi.SetupDiGetDeviceInstanceIdW.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(SP_DEVINFO_DATA),
    wintypes.LPWSTR,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_setupapi.SetupDiGetDeviceInstanceIdW.restype = wintypes.BOOL

_setupapi.SetupDiGetDeviceRegistryPropertyW.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(SP_DEVINFO_DATA),
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(ctypes.c_ubyte),
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_setupapi.SetupDiGetDeviceRegistryPropertyW.restype = wintypes.BOOL

_setupapi.SetupDiSetClassInstallParamsW.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(SP_DEVINFO_DATA),
    ctypes.POINTER(SP_CLASSINSTALL_HEADER),
    wintypes.DWORD,
]
_setupapi.SetupDiSetClassInstallParamsW.restype = wintypes.BOOL

_setupapi.SetupDiCallClassInstaller.argtypes = [
    wintypes.DWORD,
    ctypes.c_void_p,
    ctypes.POINTER(SP_DEVINFO_DATA),
]
_setupapi.SetupDiCallClassInstaller.restype = wintypes.BOOL

_cfgmgr32.CM_Get_DevNode_Status.argtypes = [
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
    wintypes.DWORD,
    wintypes.DWORD,
]
_cfgmgr32.CM_Get_DevNode_Status.restype = wintypes.DWORD

_kernel32.GetLogicalProcessorInformationEx.argtypes = [
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.DWORD),
]
_kernel32.GetLogicalProcessorInformationEx.restype = wintypes.BOOL


@dataclass
class GpuDevice:
    index: int
    name: str
    vendor: str
    pnp_device_id: str
    driver_version: str
    is_started: bool
    problem_code: int


@dataclass
class CoreInfo:
    core_index: int
    logical_cpus: list[int]
    efficiency_class: int  # 0 on uniform CPUs; higher = P-core on Intel hybrid


@dataclass
class CpuTopology:
    name: str
    physical_cores: int
    logical_cores: int
    cores: list[CoreInfo]
    has_hybrid_cores: bool

    def core_label(self, logical_cpu: int) -> str:
        for core in self.cores:
            if logical_cpu in core.logical_cpus:
                smt_idx = core.logical_cpus.index(logical_cpu)
                if self.has_hybrid_cores:
                    prefix = "P" if core.efficiency_class > 0 else "E"
                    return f"{prefix}{core.core_index}-T{smt_idx}"
                if len(core.logical_cpus) > 1:
                    return f"C{core.core_index}-T{smt_idx}"
                return f"C{core.core_index}"
        return f"CPU{logical_cpu}"


def is_admin() -> bool:
    return bool(_shell32.IsUserAnAdmin())


def enable_vt100() -> bool:
    handle = _kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
    if handle == INVALID_HANDLE_VALUE or handle is None:
        return False
    mode = wintypes.DWORD()
    if not _kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return False
    if mode.value & ENABLE_VIRTUAL_TERMINAL_PROCESSING:
        return True
    return bool(_kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING))


def _get_reg_property_str(dev_info: ctypes.c_void_p, dev_data: SP_DEVINFO_DATA, prop: int) -> str:
    req_size = wintypes.DWORD(0)
    _setupapi.SetupDiGetDeviceRegistryPropertyW(
        dev_info, ctypes.byref(dev_data), prop, None, None, 0, ctypes.byref(req_size)
    )
    if req_size.value == 0:
        return ""
    buf = (ctypes.c_ubyte * req_size.value)()
    if not _setupapi.SetupDiGetDeviceRegistryPropertyW(
        dev_info, ctypes.byref(dev_data), prop, None, buf, req_size.value, None
    ):
        return ""
    raw = bytes(buf).decode("utf-16-le", errors="ignore")
    return raw.rstrip("\x00").split("\x00")[0]


def _get_driver_version_from_reg(driver_key_rel: str) -> str:
    if not driver_key_rel:
        return "Unknown"
    reg_path = f"SYSTEM\\CurrentControlSet\\Control\\Class\\{driver_key_rel}"
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, reg_path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        ) as key:
            val, _ = winreg.QueryValueEx(key, "DriverVersion")
            return str(val)
    except OSError:
        return "Unknown"


def _classify_vendor(pnp_id: str, name: str) -> str:
    upper = pnp_id.upper()
    if "VEN_10DE" in upper or "NVIDIA" in name.upper():
        return "NVIDIA"
    if "VEN_1002" in upper or "AMD" in name.upper() or "RADEON" in name.upper():
        return "AMD"
    if "VEN_8086" in upper or "INTEL" in name.upper():
        return "Intel"
    return "Other"


def detect_gpus(include_non_pci: bool = False) -> list[GpuDevice]:
    """Enumerate display adapters via SetupAPI without WMI overhead."""
    dev_info = _setupapi.SetupDiGetClassDevsW(
        ctypes.byref(GUID_DEVCLASS_DISPLAY), None, None, DIGCF_PRESENT
    )
    if not dev_info or dev_info == INVALID_HANDLE_VALUE:
        raise OSError(f"SetupDiGetClassDevsW failed with Win32 error {ctypes.get_last_error()}")

    gpus: list[GpuDevice] = []
    try:
        idx = 0
        while True:
            dev_data = SP_DEVINFO_DATA()
            dev_data.cbSize = ctypes.sizeof(SP_DEVINFO_DATA)
            if not _setupapi.SetupDiEnumDeviceInfo(dev_info, idx, ctypes.byref(dev_data)):
                err = ctypes.get_last_error()
                if err == ERROR_NO_MORE_ITEMS:
                    break
                raise OSError(f"SetupDiEnumDeviceInfo failed with Win32 error {err}")
            idx += 1

            id_buf = ctypes.create_unicode_buffer(512)
            if not _setupapi.SetupDiGetDeviceInstanceIdW(
                dev_info, ctypes.byref(dev_data), id_buf, 512, None
            ):
                continue
            pnp_id = id_buf.value

            if not include_non_pci and not pnp_id.upper().startswith("PCI\\"):
                LOG_WIN32.debug("Skipping non-PCI display adapter: %s", pnp_id)
                continue

            name = (
                _get_reg_property_str(dev_info, dev_data, SPDRP_FRIENDLYNAME)
                or _get_reg_property_str(dev_info, dev_data, SPDRP_DEVICEDESC)
                or pnp_id
            )
            driver_key = _get_reg_property_str(dev_info, dev_data, SPDRP_DRIVER)
            driver_version = _get_driver_version_from_reg(driver_key)

            status = wintypes.DWORD(0)
            problem = wintypes.DWORD(0)
            cm_res = _cfgmgr32.CM_Get_DevNode_Status(
                ctypes.byref(status), ctypes.byref(problem), dev_data.DevInst, 0
            )
            is_started = (cm_res == CR_SUCCESS) and bool(status.value & DN_STARTED)
            problem_code = problem.value if cm_res == CR_SUCCESS else -1

            gpus.append(
                GpuDevice(
                    index=len(gpus),
                    name=name,
                    vendor=_classify_vendor(pnp_id, name),
                    pnp_device_id=pnp_id,
                    driver_version=driver_version,
                    is_started=is_started,
                    problem_code=problem_code,
                )
            )
    finally:
        _setupapi.SetupDiDestroyDeviceInfoList(dev_info)

    return gpus


def detect_cpu_topology() -> CpuTopology:
    """Detect CPU name, physical cores, SMT siblings, and hybrid P/E efficiency classes."""
    cpu_name = "Unknown CPU"
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as key:
            val, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            cpu_name = str(val).strip()
    except OSError:
        pass

    buf_len = wintypes.DWORD(0)
    _kernel32.GetLogicalProcessorInformationEx(RelationProcessorCore, None, ctypes.byref(buf_len))
    if buf_len.value == 0:
        logical = os.cpu_count() or 1
        cores = [CoreInfo(i, [i], 0) for i in range(logical)]
        return CpuTopology(cpu_name, logical, logical, cores, False)

    buf = (ctypes.c_ubyte * buf_len.value)()
    if not _kernel32.GetLogicalProcessorInformationEx(
        RelationProcessorCore, ctypes.byref(buf), ctypes.byref(buf_len)
    ):
        logical = os.cpu_count() or 1
        cores = [CoreInfo(i, [i], 0) for i in range(logical)]
        return CpuTopology(cpu_name, logical, logical, cores, False)

    cores: list[CoreInfo] = []
    offset = 0
    base_addr = ctypes.addressof(buf)
    efficiency_classes: set[int] = set()

    while offset < buf_len.value:
        entry = ctypes.cast(
            base_addr + offset, ctypes.POINTER(SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)
        ).contents
        if entry.Relationship == RelationProcessorCore:
            eff_class = entry.Processor.EfficiencyClass
            efficiency_classes.add(eff_class)
            group_count = entry.Processor.GroupCount
            group_array_addr = (
                base_addr
                + offset
                + SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX.Processor.offset
                + PROCESSOR_RELATIONSHIP.GroupMask.offset
            )
            logical_cpus: list[int] = []
            for g in range(group_count):
                ga = ctypes.cast(
                    group_array_addr + g * ctypes.sizeof(GROUP_AFFINITY),
                    ctypes.POINTER(GROUP_AFFINITY),
                ).contents
                mask = ga.Mask
                group_base = ga.Group * 64
                bit = 0
                while mask:
                    if mask & 1:
                        logical_cpus.append(group_base + bit)
                    mask >>= 1
                    bit += 1
            cores.append(CoreInfo(len(cores), logical_cpus, eff_class))
        offset += entry.Size

    logical_total = sum(len(c.logical_cpus) for c in cores) or (os.cpu_count() or 1)
    return CpuTopology(
        name=cpu_name,
        physical_cores=len(cores),
        logical_cores=logical_total,
        cores=cores,
        has_hybrid_cores=len(efficiency_classes) > 1,
    )


def get_basic_display_start_type() -> int | None:
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\BasicDisplay",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as key:
            return int(winreg.QueryValueEx(key, "Start")[0])
    except OSError:
        return None


def _open_device_info(hwid: str) -> tuple[ctypes.c_void_p, SP_DEVINFO_DATA] | None:
    dev_info = _setupapi.SetupDiCreateDeviceInfoList(None, None)
    if not dev_info or dev_info == INVALID_HANDLE_VALUE:
        LOG_WIN32.error(
            "SetupDiCreateDeviceInfoList failed for %s: error %d", hwid, ctypes.get_last_error()
        )
        return None

    dev_data = SP_DEVINFO_DATA()
    dev_data.cbSize = ctypes.sizeof(SP_DEVINFO_DATA)
    if not _setupapi.SetupDiOpenDeviceInfoW(dev_info, hwid, None, 0, ctypes.byref(dev_data)):
        LOG_WIN32.error(
            "SetupDiOpenDeviceInfoW failed for %s: error %d", hwid, ctypes.get_last_error()
        )
        _setupapi.SetupDiDestroyDeviceInfoList(dev_info)
        return None

    return dev_info, dev_data


def _set_driver_state(hwid: str, state: int) -> bool:
    opened = _open_device_info(hwid)
    if opened is None:
        return False
    dev_info, dev_data = opened

    try:
        params = SP_PROPCHANGE_PARAMS()
        params.ClassInstallHeader.cbSize = ctypes.sizeof(SP_CLASSINSTALL_HEADER)
        params.ClassInstallHeader.InstallFunction = DIF_PROPERTYCHANGE
        params.StateChange = state
        params.Scope = DICS_FLAG_GLOBAL
        params.HwProfile = 0

        if not _setupapi.SetupDiSetClassInstallParamsW(
            dev_info,
            ctypes.byref(dev_data),
            ctypes.byref(params.ClassInstallHeader),
            ctypes.sizeof(params),
        ):
            LOG_WIN32.error(
                "SetupDiSetClassInstallParamsW failed for %s: error %d", hwid, ctypes.get_last_error()
            )
            return False

        if not _setupapi.SetupDiCallClassInstaller(
            DIF_PROPERTYCHANGE, dev_info, ctypes.byref(dev_data)
        ):
            LOG_WIN32.error(
                "SetupDiCallClassInstaller failed for %s: error %d", hwid, ctypes.get_last_error()
            )
            return False

        return True
    finally:
        _setupapi.SetupDiDestroyDeviceInfoList(dev_info)


def _wait_for_device_started(hwid: str, timeout_sec: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        opened = _open_device_info(hwid)
        if opened is not None:
            dev_info, dev_data = opened
            try:
                status = wintypes.DWORD(0)
                problem = wintypes.DWORD(0)
                if (
                    _cfgmgr32.CM_Get_DevNode_Status(
                        ctypes.byref(status), ctypes.byref(problem), dev_data.DevInst, 0
                    )
                    == CR_SUCCESS
                ):
                    if (status.value & DN_STARTED) and not (status.value & DN_HAS_PROBLEM):
                        return True
            finally:
                _setupapi.SetupDiDestroyDeviceInfoList(dev_info)
        time.sleep(0.25)
    return False


def restart_driver(hwid: str, settle_seconds: float = 1.5) -> bool:
    """Disable and re-enable a GPU device, verifying it returns to DN_STARTED."""
    if not _set_driver_state(hwid, DICS_DISABLE):
        LOG_WIN32.error("Failed to disable GPU driver: %s", hwid)
        return False

    time.sleep(settle_seconds)

    enabled = False
    for attempt in range(3):
        if _set_driver_state(hwid, DICS_ENABLE):
            enabled = True
            break
        LOG_WIN32.warning("Enable attempt %d failed for %s, retrying...", attempt + 1, hwid)
        time.sleep(1.0)

    if not enabled:
        LOG_WIN32.error("Failed to re-enable GPU driver: %s", hwid)
        return False

    if not _wait_for_device_started(hwid, timeout_sec=12.0):
        LOG_WIN32.warning("GPU driver %s did not report DN_STARTED within timeout", hwid)
        return False

    time.sleep(settle_seconds)
    return True


def _affinity_policy_subkey(hwid: str) -> str:
    return (
        f"SYSTEM\\CurrentControlSet\\Enum\\{hwid}"
        f"\\Device Parameters\\Interrupt Management\\Affinity Policy"
    )


def snapshot_affinity(hwids: list[str]) -> dict[str, dict]:
    """Capture original Interrupt Management\\Affinity Policy values for safe restoration."""
    backup: dict[str, dict] = {}
    for hwid in hwids:
        subkey = _affinity_policy_subkey(hwid)
        entry: dict[str, object] = {
            "key_existed": False,
            "DevicePolicy": None,
            "AssignmentSetOverride": None,
        }
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, subkey, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY
            ) as key:
                entry["key_existed"] = True
                try:
                    val, _ = winreg.QueryValueEx(key, "DevicePolicy")
                    entry["DevicePolicy"] = int(val)
                except FileNotFoundError:
                    pass
                try:
                    val, _ = winreg.QueryValueEx(key, "AssignmentSetOverride")
                    if isinstance(val, bytes):
                        entry["AssignmentSetOverride"] = val.hex()
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        backup[hwid] = entry
    return backup


def save_affinity_backup(backup: dict[str, dict], path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(backup, f, indent=2)


def load_affinity_backup(path: str) -> dict[str, dict] | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def clear_affinity_backup(path: str) -> None:
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def apply_affinity(hwids: list[str], cpu: int) -> bool:
    """Assign GPU driver interrupt affinity to a single logical CPU and restart the driver."""
    if cpu < 0:
        raise ValueError(f"CPU index must be >= 0, got {cpu}")

    mask = 1 << cpu
    byte_len = max(1, (mask.bit_length() + 7) // 8)
    le_bytes = mask.to_bytes(byte_len, "little")

    for hwid in hwids:
        subkey = _affinity_policy_subkey(hwid)
        with winreg.CreateKeyEx(
            winreg.HKEY_LOCAL_MACHINE,
            subkey,
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY,
        ) as key:
            winreg.SetValueEx(key, "DevicePolicy", 0, winreg.REG_DWORD, 4)
            winreg.SetValueEx(key, "AssignmentSetOverride", 0, winreg.REG_BINARY, le_bytes)

        if not restart_driver(hwid):
            LOG_WIN32.error("Failed to restart driver after applying affinity to %s", hwid)
            return False

    return True


def restore_affinity(hwids: list[str], backup: dict[str, dict] | None = None) -> bool:
    """Restore original affinity policy (from backup if provided, else delete overrides)."""
    all_ok = True
    for hwid in hwids:
        subkey = _affinity_policy_subkey(hwid)
        orig = backup.get(hwid) if backup else None

        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                subkey,
                0,
                winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY,
            ) as key:
                if orig and orig.get("DevicePolicy") is not None:
                    winreg.SetValueEx(key, "DevicePolicy", 0, winreg.REG_DWORD, int(orig["DevicePolicy"]))
                else:
                    try:
                        winreg.DeleteValue(key, "DevicePolicy")
                    except FileNotFoundError:
                        pass

                if orig and orig.get("AssignmentSetOverride") is not None:
                    raw_bytes = bytes.fromhex(str(orig["AssignmentSetOverride"]))
                    winreg.SetValueEx(key, "AssignmentSetOverride", 0, winreg.REG_BINARY, raw_bytes)
                else:
                    try:
                        winreg.DeleteValue(key, "AssignmentSetOverride")
                    except FileNotFoundError:
                        pass
        except FileNotFoundError:
            LOG_WIN32.debug("Affinity policy key does not exist for %s", hwid)

        if not restart_driver(hwid):
            LOG_WIN32.error("Failed to restart driver while restoring affinity for %s", hwid)
            all_ok = False

    return all_ok


_CTRL_HANDLER_REF = None


def install_console_ctrl_handler(on_signal: Callable[[int], bool]) -> None:
    """Register a Windows console control handler for Ctrl+C / Ctrl+Break / Close."""
    global _CTRL_HANDLER_REF
    HANDLER_ROUTINE = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)

    def _handler(ctrl_type: int) -> bool:
        return bool(on_signal(ctrl_type))

    _CTRL_HANDLER_REF = HANDLER_ROUTINE(_handler)
    _kernel32.SetConsoleCtrlHandler(_CTRL_HANDLER_REF, True)
