# Keeping a keyboard and mouse together across Easy-Switch hosts

A Logitech keyboard and mouse that share several Easy-Switch hosts (for example a Mac, a Windows PC and a Linux
machine with a Bolt receiver) can be made to switch together when only the keyboard's Easy-Switch key is pressed.
Logi Options+ does this on Windows and macOS. This document describes how to get the same behavior with Solaar
on the Linux host, and a pitfall that makes Options+ ignore the Linux host.

## Moving the mouse when the keyboard leaves this machine

When the keyboard switches away, it sends a `CHANGE HOST` notification to the receiver just before it disconnects.
A Solaar rule can react to that notification and tell the mouse to switch to the same host.

`~/.config/solaar/rules.yaml` (host index in the third byte of the notification, `1:` and `2:` are the target
Easy-Switch slots as listed by `solaar show`):

```yaml
%YAML 1.3
---
- Feature: CHANGE HOST
- TestBytes: [1, 2, 0, 0]
- Execute: [python3, /path/to/Solaar/tools/solaar_remote_config.py, "<mouse serial>", change-host, "1:<host 1 name>"]
...
---
- Feature: CHANGE HOST
- TestBytes: [1, 2, 1, 1]
- Execute: [python3, /path/to/Solaar/tools/solaar_remote_config.py, "<mouse serial>", change-host, "2:<host 2 name>"]
...
```

`tools/solaar_remote_config.py` sends the `change-host` setting to the already running Solaar instance over its
GApplication interface. `solaar config` cannot be used here: it opens the receiver a second time while the running
instance is polling it, which races and can fail with "no online device found".

Only a rule on this machine can move the mouse *away* from it. Moving the mouse *to* this machine has to be done
by whatever runs on the other host (Options+ on Windows and macOS).

## Why the mouse did not follow to the Linux host

Options+ matches the keyboard's Easy-Switch slot to a slot on each linked device **by host name**, not by slot
number. In the Options+ log this appears as:

```
Follow device dev00000003 with same host as the keyboard not found .
```

Solaar used to write the system hostname (for example `TP-X260`) into the current host slot of every device that
it read host names from. Options+ shows and caches an entry for a Bolt receiver slot as "Logitech Bolt receiver",
so the keyboard's and mouse's names for the same slot differed and the link was not found.

## The `host_name` file

To make Solaar store a fixed name instead of the system hostname, create `~/.config/solaar/host_name` with the name
on a single line:

```
Logitech Bolt receiver
```

If the file is missing or empty, Solaar keeps the previous behavior and uses the system hostname. The name is
written when Solaar reads host names from a device that is currently connected to this machine (device connect,
`solaar show`, the UI settings). Use the same name for every device on this host. Then clean up the stale name
in Options+ on the other computers (quit the agent fully and restart it).

Do not run an older Solaar that does not know `host_name` (for example a packaged release) against these devices;
it will write the system hostname again the next time it reads host names.

## Renaming without waiting for a connect: `tools/solaar_set_host_name.py`

`tools/solaar_set_host_name.py` writes a name directly to the current host slot of every online device that supports
HOSTS INFO. It opens the receiver itself, so stop the running Solaar first:

```
PYTHONPATH=lib python3 tools/solaar_set_host_name.py "Logitech Bolt receiver" [device-serial ...]
```

## Running Solaar from a source tree at login

To use a build that understands `host_name`, start it from the source tree. A user-level autostart entry
(`~/.config/autostart/solaar.desktop`) overrides `/etc/xdg/autostart/solaar.desktop`:

```ini
[Desktop Entry]
Name=Solaar (source tree)
Exec=/path/to/Solaar/bin/solaar --window=hide
Icon=solaar
Terminal=false
Type=Application
```

## Summary of code changes

* `lib/logitech_receiver/hidpp20.py`: new `configured_host_name()`; `get_host_names()` writes the configured name,
  falling back to the system hostname.
* `tools/solaar_set_host_name.py`: new tool to set the current host name on devices.
* `tools/solaar_remote_config.py`: forwards a `config` command to the running instance (added earlier).
* Tests: host-name fixtures use a temporary `XDG_CONFIG_HOME`; new test for `configured_host_name()`.
