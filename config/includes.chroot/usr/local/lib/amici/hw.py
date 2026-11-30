#!/usr/bin/env python3
"""Модуль железа Amici: находит недостающие прошивки и (от root) ставит нужные пакеты Debian.
Команды: hw.py scan | hw.py fix"""
import json, os, re, subprocess, sys, time

STATUS = "/var/lib/amici/hw-status.json"
# файл прошивки (начало пути) -> пакет Debian; порядок важен
FW_MAP = [
    (r"^(intel/sof|sof)", "firmware-sof-signed"),
    (r"^iwlwifi", "firmware-iwlwifi"),
    (r"^(rtl_nic|rtl_bt|rtlwifi|rtw8|rtl8)", "firmware-realtek"),
    (r"^brcm/", "firmware-brcm80211"),
    (r"^(ath9k|ath10k|ath11k|ath12k|ar3k|ath3k)", "firmware-atheros"),
    (r"^(mrvl|libertas)", "firmware-libertas"),
    (r"^(ti-connectivity|ti/)", "firmware-ti-connectivity"),
    (r"^(amdgpu|radeon)", "firmware-amd-graphics"),
    (r"^(cirrus|intel/avs)", "firmware-intel-sound"),
    (r"^(i915|intel/|nvidia/|rt2|rt3|mediatek|mt7)", "firmware-misc-nonfree"),
]

def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except Exception as e:
        class R: stdout = ""; stderr = str(e); returncode = 1
        return R()

def installed(pkg):
    return run(["dpkg", "-s", pkg]).returncode == 0

def dmi(name):
    try:
        return open("/sys/class/dmi/id/" + name).read().strip()
    except OSError:
        return "?"

def devices():
    out, devs, cur = run(["lspci", "-nnk"]).stdout, [], None
    for line in out.splitlines():
        if line and not line[0].isspace():
            cur = {"name": line.split(" ", 1)[1] if " " in line else line, "driver": ""}
            devs.append(cur)
        elif "Kernel driver in use:" in line and cur is not None:
            cur["driver"] = line.split(":", 1)[1].strip()
    base = "/sys/bus/sdio/devices"
    if os.path.isdir(base):
        for d in sorted(os.listdir(base)):
            try:
                ven = open("%s/%s/vendor" % (base, d)).read().strip()
                dev = open("%s/%s/device" % (base, d)).read().strip()
            except OSError:
                continue
            drv = os.path.basename(os.path.realpath("%s/%s/driver" % (base, d))) if os.path.exists("%s/%s/driver" % (base, d)) else ""
            devs.append({"name": "SDIO %s:%s" % (ven, dev), "driver": drv})
    return devs

def scan():
    log = run(["dmesg"]).stdout
    files = set(re.findall(r"Direct firmware load for (\S+) failed", log))
    files |= set(re.findall(r"failed to load (\S+) \(-\d+\)", log))
    items, unknown = [], []
    for f in sorted(files):
        pkg = next((p for rx, p in FW_MAP if re.match(rx, f)), None)
        if pkg:
            items.append({"file": f, "package": pkg, "installed": installed(pkg)})
        else:
            unknown.append(f)
    if os.path.isdir("/sys/firmware/efi"):
        fw = "UEFI " + (open("/sys/firmware/efi/fw_platform_size").read().strip() if os.path.exists("/sys/firmware/efi/fw_platform_size") else "?")
    else:
        fw = "BIOS"
    net = run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "dev"]).stdout.strip().splitlines()
    return {"time": int(time.time()), "model": dmi("sys_vendor") + " " + dmi("product_name"),
            "firmware": fw, "devices": devices(), "items": items, "unknown": unknown, "network": net, "restart_needed": False}

def save(st):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    with open(STATUS, "w") as f:
        json.dump(st, f, ensure_ascii=False)
    os.chmod(STATUS, 0o644)

def fix():
    st = scan()
    need = sorted({i["package"] for i in st["items"] if not i["installed"]})
    if need:
        run(["apt-get", "update"])
        r = run(["apt-get", "install", "-y"] + need)
        st["log"] = (r.stdout + r.stderr)[-600:]
        for i in st["items"]:
            i["installed"] = installed(i["package"])
        st["restart_needed"] = any(i["installed"] for i in st["items"] if i["package"] in need)
    save(st)
    return st

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    st = fix() if cmd == "fix" else scan()
    if cmd == "scan" and os.geteuid() == 0:
        save(st)
    print(json.dumps(st, ensure_ascii=False, indent=2))
