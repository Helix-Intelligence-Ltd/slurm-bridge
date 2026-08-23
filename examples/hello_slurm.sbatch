#!/usr/bin/env bash
#SBATCH --job-name=slurm-bridge-hello
#SBATCH --output=slurm-bridge-hello-%j.out
#SBATCH --time=00:05:00

set -euo pipefail

echo "SLURM_BRIDGE_HELLO"
echo "host=$(hostname)"
echo "user=$(whoami)"
echo "job_id=${SLURM_JOB_ID:-unknown}"
date -u +"utc=%Y-%m-%dT%H:%M:%SZ"
