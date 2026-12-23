#!/bin/bash
# after_chain.sh - wait until no school_chain.sh is running, then run the chain given (the demonstrations take the
# dummy's room one at a time, so one chain follows another without my watching).
#
#   cd bot && nohup setsid bash tools/after_chain.sh demo fengshan 3 demo wanyue 3 … > logs/duel-lab/chain-C.out 2>&1 &
while pgrep -f '[s]chool_chain\.sh' > /dev/null; do sleep 10; done
exec bash "$(dirname "$0")/school_chain.sh" "$@"
