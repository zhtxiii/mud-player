#!/bin/bash
# install.sh - the game server and the long training as units of the user's systemd, so that
# they come up by themselves after a reboot of the machine (at boot when lingering is allowed
# for this user, otherwise at the first login) and the driver is started again after a crash.
#
#   run/systemd-user/install.sh              install, enable and start both now
#   run/systemd-user/install.sh --no-start   install and enable only
#   run/systemd-user/install.sh --remove     disable them and take the copies away (what runs
#                                            keeps running; stop it with run/stop-long.sh and
#                                            run/stop-mud.sh)
#   run/systemd-user/install.sh --status     what systemd knows about the two units
#
# The units are the templates *.service.in next to this script with @ROOT@ replaced by the root
# of this directory tree; the copies go to ~/.config/systemd/user/.  Everything stays with this
# user, no administrator is needed (on 2026-12-05 `loginctl enable-linger` was accepted without
# a password; without it the units wait for the first login).
#
# A server or a supervisor that runs already (started by run/start-mud.sh / run/start-long.sh)
# is not touched: the server unit would only find the port taken and stay inactive.  Stop those
# first (run/stop-long.sh, then run/stop-mud.sh); `--no-start` installs while they run.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
DEST="$HOME/.config/systemd/user"
UNITS=(mud-server.service mud-training.service)
PORT=4000

case "${1:-}" in
    '') mode=start ;;
    --no-start) mode=nostart ;;
    --remove) mode=remove ;;
    --status) mode=status ;;
    *) echo "usage: $0 [--no-start | --remove | --status]" >&2; exit 2 ;;
esac

listening() { ss -ltn 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}\$"; }

if [[ "$mode" == status ]]; then
    systemctl --user list-units --all 'mud-*' --no-pager
    for u in "${UNITS[@]}"; do
        echo "$u: $(systemctl --user is-enabled "$u" 2>/dev/null || true), $(systemctl --user is-active "$u" 2>/dev/null || true)"
    done
    if loginctl show-user "$USER" 2>/dev/null | grep -q 'Linger=yes'; then
        echo "lingering is on: the units start at boot"
    else
        echo "lingering is off: the units start at the first login (loginctl enable-linger turns it on)"
    fi
    listening && echo "something listens on 127.0.0.1:$PORT" || echo "nothing listens on 127.0.0.1:$PORT"
    exit 0
fi

if [[ "$mode" == remove ]]; then
    systemctl --user disable "${UNITS[@]}" 2>/dev/null || true
    rm -f "${UNITS[@]/#/$DEST/}"
    systemctl --user daemon-reload
    echo "the units are disabled and their copies removed from $DEST; what runs keeps running"
    exit 0
fi

mkdir -p "$DEST"
for u in "${UNITS[@]}"; do
    sed -e "s%@ROOT@%$ROOT%g" "$HERE/$u.in" > "$DEST/$u"
done
chmod +x "$HERE/stop-training.sh"
systemctl --user daemon-reload
systemctl --user enable "${UNITS[@]}" >/dev/null
echo "installed and enabled in $DEST: ${UNITS[*]}"
if loginctl show-user "$USER" 2>/dev/null | grep -q 'Linger=yes'; then
    echo "lingering is on: they start at boot"
else
    echo "lingering is off: they start at the first login (loginctl enable-linger turns it on)"
fi
[[ "$mode" == start ]] || exit 0

if listening; then
    echo "something listens on 127.0.0.1:$PORT already: the server unit is not started (stop it with run/stop-mud.sh first)"
else
    systemctl --user start mud-server.service
    t=0
    while (( t < 120 )) && ! listening; do
        sleep 0.5
        t=$((t + 1))
    done
    listening && echo "mud-server.service: the game listens on 127.0.0.1:$PORT (pid $(systemctl --user show mud-server.service -p MainPID --value))" \
        || echo "mud-server.service: nothing listens on 127.0.0.1:$PORT yet - see run/driver.err.log and: systemctl --user status mud-server.service"
fi
if pgrep -f '[t]x_keep\.py' >/dev/null; then
    echo "a supervisor runs already: mud-training.service is not started (stop it with run/stop-long.sh first)"
else
    systemctl --user start mud-training.service
    echo "mud-training.service: $(systemctl --user is-active mud-training.service)"
fi
