#!/usr/bin/env python3
"""Fast remote config setter for an already-running Solaar daemon.

The `solaar config` CLI always re-opens and re-enumerates the receiver
itself before (optionally) forwarding to a running GUI/daemon instance for
display sync. When a Solaar daemon is already actively polling the same
receiver, that fresh enumeration races with the daemon and can hang or fail
outright ("no online device found").

This script skips the local enumeration entirely and talks directly to the
already-running daemon's Gio.Application remote-instance handler
(`solaar.ui._command_line`), which uses the daemon's own already-open
in-memory device list -- no new hidraw connection, no contention.

Usage:
    solaar_remote_config.py <device-serial-or-unitId> <setting-name> <value> [key]

Exits non-zero (with no daemon interaction possible) if no Solaar instance
is currently registered as the remote owner of the app id -- i.e. if no
daemon is running to handle the request.
"""
from __future__ import annotations

import sys

import gi
import yaml

gi.require_version("Gtk", "3.0")
from gi.repository import Gio  # noqa: E402
from gi.repository import Gtk  # noqa: E402

APP_ID = "io.github.pwr_solaar.solaar"


def main() -> int:
    if len(sys.argv) < 4:
        print(f"usage: {sys.argv[0]} <device-serial-or-unitId> <setting-name> <value> [key]", file=sys.stderr)
        return 2

    device_id, setting_name, value = sys.argv[1], sys.argv[2], sys.argv[3]
    key = sys.argv[4] if len(sys.argv) > 4 else None

    if not Gtk.init_check()[0]:
        print("error: could not initialize Gtk (no display?)", file=sys.stderr)
        return 1

    application = Gtk.Application.new(APP_ID, Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    application.register()

    if not application.get_is_remote():
        print("error: no running Solaar daemon found to forward the command to", file=sys.stderr)
        return 1

    argl = ["config", device_id, setting_name]
    if key is not None:
        argl.append(key)
    argl.append(value)

    application.run([yaml.dump(argl)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
