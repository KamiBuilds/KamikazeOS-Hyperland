#!/usr/bin/python3
"""One-shot NetworkManager client. The password only enters through stdin."""
import json
import os
import pwd
import sys
import time
from gi.repository import Gio, GLib

NM = "org.freedesktop.NetworkManager"
ROOT = "/org/freedesktop/NetworkManager"
V = GLib.Variant
bus = None


def call(path, interface, method, signature=None, args=()):
    global bus
    if bus is None:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    params = V(signature, args) if signature else None
    return bus.call_sync(NM, path, interface, method, params, None,
                         Gio.DBusCallFlags.NONE, 6000, None).unpack()


def props(path, suffix):
    return call(path, "org.freedesktop.DBus.Properties", "GetAll",
                "(s)", (NM + suffix,))[0]


def security(ap):
    flags = ap["WpaFlags"] | ap["RsnFlags"]
    if flags & (0x200 | 0x2000): return "Enterprise"
    if flags & (0x800 | 0x1000): return "Enhanced open"
    if flags & 0x400: return "WPA3"
    if flags & 0x100: return "WPA2" if ap["RsnFlags"] else "WPA"
    return "Other" if flags or ap["Flags"] & 1 else "Open"


def devices():
    for path in call(ROOT, NM, "GetDevices")[0]:
        info = props(path, ".Device")
        if info["DeviceType"] == 2 and info["State"] >= 30:
            yield path, info


def profiles(info):
    result = {}
    for path in info["AvailableConnections"]:
        try:
            settings = call(path, NM+".Settings.Connection", "GetSettings")[0]
        except GLib.Error:
            continue
        wifi = settings.get("802-11-wireless", {})
        key = settings.get("802-11-wireless-security", {}).get("key-mgmt", "none")
        result[bytes(wifi.get("ssid", [])), key] = path
    return result


KEYS = {"Open":"none", "Enhanced open":"owe", "WPA":"wpa-psk",
        "WPA2":"wpa-psk", "WPA3":"sae", "Enterprise":"wpa-eap"}


def networks(scan=False):
    found = {}
    notice = ""
    for dev, info in devices():
        radio = props(dev, ".Device.Wireless")
        if scan:
            try:
                call(dev, NM+".Device.Wireless", "RequestScan", "(a{sv})", ({},))
                previous = radio.get("LastScan")
                for _ in range(24):
                    time.sleep(.25)
                    radio = props(dev, ".Device.Wireless")
                    if radio.get("LastScan") != previous: break
            except GLib.Error:
                notice = "Showing recent results. Try refreshing in a moment."
        saved = profiles(info)
        for path in radio["AccessPoints"]:
            try:
                ap = props(path, ".AccessPoint")
            except GLib.Error:
                continue
            ssid = bytes(ap["Ssid"])
            if not ssid or not ssid.strip(b"\x00"): continue
            sec = security(ap)
            profile = saved.get((ssid, KEYS.get(sec)), "")
            if sec == "WPA3" and ap["RsnFlags"] & 0x100 and not profile:
                profile = saved.get((ssid, "wpa-psk"), "")
            name = "".join(c if c.isprintable() else "�" for c in ssid.decode(errors="replace"))
            row = dict(name=name, sec=sec, strength=ap["Strength"], dev=dev, ap=path,
                       active=path == radio["ActiveAccessPoint"] and info["State"] == 100,
                       saved=bool(profile), profile=profile, ssid=list(ssid))
            key = ssid, sec
            old = found.get(key)
            if not old or (row["active"],row["strength"]) > (old["active"],old["strength"]):
                found[key] = row
    return sorted(found.values(), key=lambda r:(not r["active"],-r["strength"])), notice


def join(row, password):
    if row["active"]: return "Already connected."
    dev, ap = row["dev"], row["ap"]
    if row["saved"]:
        active = call(ROOT, NM, "ActivateConnection", "(ooo)", (row["profile"],dev,ap))[0]
    else:
        sec = row["sec"]
        if sec in ("Enterprise","Other"):
            return "This network needs a setup profile from its administrator."
        user = pwd.getpwuid(os.getuid()).pw_name
        settings = {"connection":{"type":V("s","802-11-wireless"),
                                  "permissions":V("as",["user:"+user+":"])},
                    "802-11-wireless":{"ssid":V("ay",row["ssid"])}}
        if sec != "Open":
            auth = {"key-mgmt":V("s",KEYS[sec])}
            if sec != "Enhanced open":
                if not password: return "Enter the Wi-Fi password."
                auth["psk"] = V("s",password)
            settings["802-11-wireless-security"] = auth
        profile, active, _ = call(ROOT,NM,"AddAndActivateConnection2",
            "(a{sa{sv}}ooa{sv})",(settings,dev,ap,{"persist":V("s","memory")}))
    for _ in range(70):
        time.sleep(.5)
        try:
            state = props(active, ".Connection.Active")["State"]
        except GLib.Error:
            break
        if state == 2:
            if not row["saved"]:
                try: call(profile,NM+".Settings.Connection","Save")
                except GLib.Error: return "Connected for this session only."
            return "Connected."
        if state in (3,4): break
    if not row["saved"]:
        try: call(profile,NM+".Settings.Connection","Delete")
        except GLib.Error: pass
    return "Couldn’t connect. Check the password and signal, then retry."


def main(request):
    rows, notice = networks(request["op"] == "scan")
    if request["op"] == "join":
        selected = request["row"]
        target = next((r for r in rows if all(r[k] == selected[k] for k in
                       ("ssid","sec","dev","ap","profile"))), None)
        notice = join(target,request.get("password","")) if target else "Network changed. Select it again."
        rows, _ = networks()
    return dict(rows=rows, notice=notice)


if __name__ == "__main__":
    try:
        result = main(json.loads(sys.stdin.readline()))
    except Exception:
        result = dict(rows=[], notice="Wi-Fi request failed. Check NetworkManager and refresh.")
    print(json.dumps(result))
