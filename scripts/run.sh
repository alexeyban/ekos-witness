#!/usr/bin/env bash
# run.sh STEP_DIR OUTFILE 'command'  — run in a pty (keeps ANSI colours), append to cmd.sh, tee to OUTFILE.
step=$1; out=$2; shift 2
echo "$*" >> "$step/cmd.sh"
COLUMNS=${COLUMNS:-128} script -qefc "stty cols ${COLUMNS:-128} 2>/dev/null; $*" /dev/null | tr -d '\r' | tee "$step/$out"
exit ${PIPESTATUS[0]}
