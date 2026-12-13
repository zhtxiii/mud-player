#!/bin/bash
# unpack_logs.sh - restores the raw session logs (bot/logs/**/session-*.raw.log) out of the .xz copies the
# repository holds; the report cites these files by line number.  Byte for byte what was logged.
# Run from the project root:   bash bot/tools/unpack_logs.sh
# (the .xz files are consumed; in a clone `git checkout -- bot/logs` brings them back)
cd "$(dirname "$0")/../.." || exit 2
find bot/logs -name '*.raw.log.xz' -print0 | xargs -0 -r -P "$(nproc)" xz -d -T1
echo "$(find bot/logs -name '*.raw.log' | wc -l) raw logs restored"
