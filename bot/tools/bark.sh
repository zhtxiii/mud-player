#!/bin/bash
# bark.sh <title> <body> [ring] - one push to the user's phone (Bark, https://bark.day.app).  The third argument, any
# word, makes it a 重要警告 whose sound loops for 30 seconds (level=critical, call=1, volume=10): it rings in silent
# mode and in 专注模式 - which needs「重要警告」allowed to the Bark app once, else it is a normal push that rings once.
# Without it: a normal push (level=active).  Prints what the Bark server answered ({"code":200,"message":"success",...}).
# 2026-12-13: the user asked to be woken when 顾星尘 has beaten 於兰天武 - "持续响铃的那种".
cd "$(dirname "$0")/../.." || exit 2
# The device key: bot/tools/bark.key (one line, not published; see bark.key.example) or $BARK_KEY.
KEY="${BARK_KEY:-$(cat "$(dirname "$0")/bark.key" 2>/dev/null)}"
[ -n "$KEY" ] || { echo "bark.sh: no device key - put it in bot/tools/bark.key, or export BARK_KEY" >&2; exit 2; }
[ $# -ge 2 ] || { echo "usage: bash bot/tools/bark.sh <title> <body> [ring]" >&2; exit 2; }
if [ -n "$3" ]; then EXTRA='{"level":"critical","call":"1","volume":"10","ttl":"86400"}'; else EXTRA='{"ttl":"3600"}'; fi
python3 -I -c '
import json, sys
d = dict(title=sys.argv[1], body=sys.argv[2], device_key=sys.argv[3], group="mud")
d.update(json.loads(sys.argv[4]))
sys.stdout.write(json.dumps(d, ensure_ascii=False))' "$1" "$2" "$KEY" "$EXTRA" \
        | curl -s -m 15 -X POST https://api.day.app/push -H 'Content-Type: application/json; charset=utf-8' --data-binary @-
echo " ($(date '+%F %T'))"
