#!/bin/bash
# school_chain.sh - the demonstrations (and the stands and waits they need) one after another, each with its own output
# file, whatever the one before came to.  Started in the background; a session is stopped for good only by its STOP file.
#
#   cd bot && nohup setsid bash tools/school_chain.sh demo shanyan 1,2 > logs/duel-lab/chain.out 2>&1 &
#
#   demo <id> <parts|->      school_demo.py <id> <parts>   (- : the whole list)
#   stand <id> <room> <分钟>  school_demo.py <id> --stand <room> <分钟>
#   wound <id> […]            school_set.py --wound --write … (the starting wound again; nobody may be online with it)
#   wait <秒>
#   stop                     the rest of the list is not run
cd "$(dirname "$0")/.." || exit 1
n=0
while [ $# -gt 0 ]; do
    n=$((n+1))
    case "$1" in
        demo)
            id=$2; parts=$3; shift 3
            [ "$parts" = "-" ] && parts=""
            echo "== $(date +%H:%M:%S) demo $id ${parts:-(全部)}  → logs/duel-lab/$id/chain-$n.out"
            python3 -X utf8 tools/school_demo.py "$id" $parts > "logs/duel-lab/$id/chain-$n.out" 2>&1
            echo "   $(date +%H:%M:%S) 退出码 $?"
            ;;
        stand)
            id=$2; room=$3; mins=$4; shift 4
            echo "== $(date +%H:%M:%S) stand $id $room $mins  → logs/duel-lab/$id/chain-$n.out"
            python3 -X utf8 tools/school_demo.py "$id" --stand "$room" "$mins" > "logs/duel-lab/$id/chain-$n.out" 2>&1
            echo "   $(date +%H:%M:%S) 退出码 $?"
            ;;
        wound)
            shift; ids=""
            while [ $# -gt 0 ] && [[ "$1" != demo && "$1" != stand && "$1" != wound && "$1" != wait && "$1" != stop ]]; do ids="$ids $1"; shift; done
            echo "== $(date +%H:%M:%S) wound$ids"
            python3 -X utf8 tools/school_set.py --wound --write $ids
            ;;
        wait)
            echo "== $(date +%H:%M:%S) wait $2"; sleep "$2"; shift 2
            ;;
        stop)
            echo "== $(date +%H:%M:%S) stop"; shift; break
            ;;
        *)
            echo "不认识的参数：$1"; exit 2
            ;;
    esac
done
echo "== $(date +%H:%M:%S) 链条走完"
