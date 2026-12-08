#!/usr/bin/env python3
"""Set the current Easy-Switch host name on paired devices of a receiver.

Writes NAME into the host slot each device is currently connected to
(HID++ HOSTS INFO set-name). Opens the receiver directly, so stop any running
Solaar daemon first, then run from a source tree:

    PYTHONPATH=lib tools/solaar_set_host_name.py "Logitech Bolt receiver" [serial ...]

With no serials, every online device that supports HOSTS INFO is renamed.
"""
from __future__ import annotations

import sys

from logitech_receiver import hidpp20
from logitech_receiver.hidpp20_constants import SupportedFeature
from solaar.cli import _receivers_and_devices

_hidpp20 = hidpp20.Hidpp20()


def main() -> int:
    if len(sys.argv) < 2:
        print(f"usage: {sys.argv[0]} <name> [device-serial ...]", file=sys.stderr)
        return 2
    name, serials = sys.argv[1], {s.upper() for s in sys.argv[2:]}
    status = 1
    for r in _receivers_and_devices():
        devices = [r] if r.isDevice else [d for d in r if d is not None]
        for dev in devices:
            if serials and (dev.serial or "").upper() not in serials:
                continue
            if not dev.online or SupportedFeature.HOSTS_INFO not in dev.features:
                continue
            before = _hidpp20.get_host_names(dev)
            ok = _hidpp20.set_host_name(dev, name)
            after = _hidpp20.get_host_names(dev)
            print(f"{dev.name} ({dev.serial}): set_host_name={ok}\n  before: {before}\n  after:  {after}")
            status = 0 if ok else 1
    return status


if __name__ == "__main__":
    sys.exit(main())
