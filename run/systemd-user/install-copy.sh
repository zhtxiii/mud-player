#!/bin/bash
# install-copy.sh - the long training of 顾星尘二 (the copy of 顾星尘: bot/copy_keep.py ->
# bot/copy_run.py) as a unit of the user's systemd, so that it comes up by itself after a reboot and
# is started again after a crash.  It needs the game server unit (mud-server.service, installed by
# install.sh) and touches nothing of 顾星尘's own unit (mud-training.service).
#
#   run/systemd-user/install-copy.sh              install, enable and start now
#   run/systemd-user/install-copy.sh --no-start   install and enable only
#   run/systemd-user/install-copy.sh --remove     disable it and take the copy away (what runs keeps
#                                                 running; stop it with: systemctl --user stop mud-copy)
#   run/systemd-user/install-copy.sh --status     what systemd knows about it
#
# The unit is the template mud-copy.service.in next to this script with @ROOT@ replaced by the root
# of this directory tree; the copy goes to ~/.config/systemd/user/.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
DEST="$HOME/.config/systemd/user"
UNIT=mud-copy.service

case "${1:-}" in
    '') mode=start ;;
    --no-start) mode=nostart ;;
    --remove) mode=remove ;;
    --status) mode=status ;;
    *) echo "usage: $0 [--no-start | --remove | --status]" >&2; exit 2 ;;
esac

if [[ "$mode" == status ]]; then
    systemctl --user list-units --all 'mud-*' --no-pager
    echo "$UNIT: $(systemctl --user is-enabled "$UNIT" 2>/dev/null || true), $(systemctl --user is-active "$UNIT" 2>/dev/null || true)"
    exit 0
fi

if [[ "$mode" == remove ]]; then
    systemctl --user disable "$UNIT" 2>/dev/null || true
    rm -f "$DEST/$UNIT"
    systemctl --user daemon-reload
    echo "$UNIT is disabled and its copy removed from $DEST; what runs keeps running"
    exit 0
fi

mkdir -p "$DEST"
if [[ ! -e "$DEST/mud-server.service" ]]; then
    echo "mud-server.service is not installed: run/systemd-user/install.sh first" >&2
    exit 1
fi
sed -e "s%@ROOT@%$ROOT%g" "$HERE/$UNIT.in" > "$DEST/$UNIT"
chmod +x "$HERE/stop-copy.sh"
systemctl --user daemon-reload
systemctl --user enable "$UNIT" >/dev/null
echo "installed and enabled in $DEST: $UNIT"
[[ "$mode" == start ]] || exit 0

if pgrep -f '[c]opy_keep\.py' >/dev/null; then
    echo "a supervisor of the copy runs already: the unit is not started (stop it first)"
else
    systemctl --user start "$UNIT"
    echo "$UNIT: $(systemctl --user is-active "$UNIT")"
fi
