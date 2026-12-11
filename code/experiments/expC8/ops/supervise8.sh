#!/usr/bin/env bash
# Resume round-8 OpenCode runs after plan-limit resets (DECISIONS round8-opencode-pacing).
# Usage: supervise8.sh MODEL KEY1[,KEY2,...] WORKERS [--with-probe]
# Each attempt tries the keys in order (run8 stops at once on a usage-limit / peak-hour error, then the next key is
# tried); after an attempt that leaves work undone it waits 60 min. Ends when the design is complete.
# SHARD=I/N in the environment: run only shard I of N (run8 --shard; parallel supervisors on different first keys);
# its logs get the suffix _sI.
set -u
cd <ROOT>
M=$1; KEYS=$2; W=$3; PROBE=${4:-}
LOG=experiments/runs/live/expC8/ops_logs; mkdir -p $LOG
SHARD=${SHARD:-}; SFX=${SHARD:+_s${SHARD%/*}}; SARG=${SHARD:+--shard $SHARD}
[ "$M" = kimi-k3.1-pro ] && want=348 || want=1856
IFS=, read -ra KS <<< "$KEYS"
if [ -n "$SHARD" ]; then   # never two runs of one shard, and never beside an unsharded run of the model
  while pgrep -f "run8 --stage main --model $M .*--shard $SHARD" >/dev/null || { pgrep -af "run8 --stage (main|smoke) --model $M " | grep -v -- --shard | grep -q run8; }; do sleep 30; done
else
  while pgrep -f "run8 --stage (main|smoke) --model $M " >/dev/null || pgrep -f "probe8 run --model $M " >/dev/null; do sleep 30; done   # never two runs of one model
fi
if [ "$PROBE" = --with-probe ]; then
  while true; do
    n=0
    for K in "${KS[@]}"; do
      n=0
      for f in S C; do
        .venv/bin/python -m experiments.expC8.probe8 run --model $M --form $f --key-name $K --max-workers 3 > $LOG/probe_${M}_$f.last 2>&1
        cat $LOG/probe_${M}_$f.last >> $LOG/probe_$M.log
        grep -qE "done 128/128|0 to ask, 256 done" $LOG/probe_${M}_$f.last && n=$((n+1))
      done
      [ $n -eq 2 ] && break
    done
    [ $n -eq 2 ] && break
    echo "$(date -u +%FT%TZ) $M probe incomplete; waiting" >> $LOG/supervise_$M.log
    sleep 3600
  done
  for K in "${KS[@]}"; do
    .venv/bin/python -m experiments.expC8.run8 --stage smoke --model $M --backend live --key-name $K >> $LOG/smoke_$M.log 2>&1 && break
  done
fi
count() { python3 -c "
import json
ok=set()
try:
  for l in open('experiments/runs/live/expC8/main/episodes_$M.jsonl'):
    r=json.loads(l)
    if not str(r.get('stop_reason','')).startswith('error'): ok.add(r['episode_id'])
except FileNotFoundError: pass
print(len(ok))"; }
while true; do
  have=$(count)
  echo "$(date -u +%FT%TZ) $M$SFX have=$have want=$want" >> $LOG/supervise_$M$SFX.log
  [ "$have" -ge "$want" ] && break
  for K in "${KS[@]}"; do
    while true; do   # a network failure or a concurrency- or rate-limit 429 keeps the key: wait 5 min and retry it
      .venv/bin/python -m experiments.expC8.run8 --stage main --model $M --backend live --key-name $K --max-workers $W --retry-errors $SARG >> $LOG/main_$M$SFX.log 2>&1
      echo "$(date -u +%FT%TZ) $M$SFX key $K: $(tail -1 $LOG/main_$M$SFX.log | cut -c1-250)" >> $LOG/supervise_$M$SFX.log
      tail -1 $LOG/main_$M$SFX.log | grep -qE "TransientFailure|concurrency limit|Rate limit exceeded" || break
      [ "$(count)" -ge "$want" ] && break
      sleep 300
    done
    [ "$(count)" -ge "$want" ] && break
  done
  [ "$(count)" -ge "$want" ] && continue
  sleep 3600
done
echo "$(date -u +%FT%TZ) $M$SFX complete" >> $LOG/supervise_$M$SFX.log
