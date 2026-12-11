#!/usr/bin/env bash
# Claude Code arm of round 8: finish the probe, then run the main design to completion, resuming after transient
# failures (network). Never resumes past a STOP file (usage limit, auth, config, 90% window caps).
set -u
cd <ROOT>
export APLAB_CLAUDE_WINDOW=always
L=experiments/runs/live/expC8/ops_logs
STOP=experiments/runs/live/expC8/claude/STOP
while pgrep -f "probe_claude8 run" >/dev/null; do sleep 30; done
for i in 1 2 3; do
  [ -e $STOP ] && { echo "$(date) STOP present; supervisor ends" >> $L/supervise_claude.log; exit 0; }
  .venv/bin/python -m experiments.expC8.claude8.probe_claude8 run >> $L/claude_probe.log 2>&1
done
.venv/bin/python -m experiments.expC8.claude8.probe_claude8 classify >> $L/claude_probe.log 2>&1
for i in $(seq 1 200); do
  [ -e $STOP ] && { echo "$(date) STOP present; supervisor ends" >> $L/supervise_claude.log; exit 0; }
  echo "$(date) main attempt $i" >> $L/supervise_claude.log
  .venv/bin/python -m experiments.expC8.claude8.run_claude8 --backend live --retry-errors >> $L/claude_main.log 2>&1
  rc=$?
  tail -2 $L/claude_main.log | cut -c1-300 >> $L/supervise_claude.log
  last=$(grep "to_run=" $L/claude_main.log | tail -1)
  case "$last" in *"to_run=0 "*) echo "$(date) nothing left to run; supervisor ends" >> $L/supervise_claude.log; exit 0;; esac
  sleep 600
done
