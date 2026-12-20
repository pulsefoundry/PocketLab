#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 prepare_models.py
for case in buck_nominal buck_lowvin_derated buck_highvin_derated slot_fault reset_i2c; do
  ngspice -n -D ngbehavior=ps -b -o "$case.log" "$case.cir"
done
