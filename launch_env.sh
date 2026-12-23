#!/usr/bin/env bash

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1

if [ -z "$AGNOS_VERSION" ]; then
  export AGNOS_VERSION="20.8"
fi

export STAGING_ROOT="/data/safe_staging"

# Haval H6 MK4: no ECU answers the FW query on this harness
export FINGERPRINT=GWM_HAVAL_H6_MK4
export SKIP_FW_QUERY=1
