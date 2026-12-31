#!/bin/bash
#SBATCH --job-name=math_kt_seeds
#SBATCH --partition=small-g
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gpus-per-node=4
#SBATCH --cpus-per-task=28
#SBATCH --mem=240G
#SBATCH --time=0-12:00:00
#SBATCH --output=math_kt_seeds_%j.out
#SBATCH --error=math_kt_seeds_%j.err
#
# Seed replicates for the paper's KT model table (Table 1).
#
# The two content-aware variants already have seeds 42/43/44 at their frozen
# config (runs/ + runs_tune3/*/idG3_seed4{3,4}). skill_only and skill_item only
# have seed 42 at their frozen config (runs/). This job trains seeds 43 and 44
# for those two variants with EXACTLY run_lumi.sh's frozen settings (same
# prepared data, same COMMON flags, same item regularization), one run per GPU,
# so every row of Table 1 can be reported as a 3-seed mean +/- SD.
#
# Output: ${PROJECT_ROOT}/runs_seeds/<variant>/seed<N>/ (same files as runs/).
# Afterwards compare_tuning.py writes runs_seeds/<variant>/tuning_comparison.json
# with the same by_val/by_cold/by_joint views used everywhere else.
#
# Submit from the modeling code directory on LUMI:
#   sbatch --account=project_462001308 run_lumi_seeds.sh

set -euo pipefail

PROJECT_ID="${KT_PROJECT_ID:-project_462001308}"
PROJECT_ROOT="${KT_PROJECT_ROOT:-/projappl/${PROJECT_ID}/math_kt}"
SCRATCH_ROOT="${KT_SCRATCH_ROOT:-/scratch/${PROJECT_ID}/math_kt}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CODE_DIR="${KT_CODE_DIR:-${SLURM_SUBMIT_DIR:-${SCRIPT_DIR}}}"

module load LUMI/25.03
module load partition/G
module load cray-python/3.11.7
module load rocm/6.2.4

PYTHON="${KT_PYTHON:-/projappl/project_462001308/math_kt/mathkt-env/bin/python}"

# Same prepared-data location and windowing as run_lumi.sh (must match exactly).
RAW_V2_PROJECT="${PROJECT_ROOT}/raw/kt_interactions_v2_item_level.csv.gz"
RAW_V2_SCRATCH="${SCRATCH_ROOT}/raw/kt_interactions_v2_item_level.csv.gz"
MAX_SEQ_LEN="${KT_MAX_SEQ_LEN:-400}"
CONTEXT_OVERLAP_FRAC="${KT_CONTEXT_OVERLAP_FRAC:-0.25}"
MAX_SESSION_GAP_DAYS="${KT_MAX_SESSION_GAP_DAYS:-30}"
MAX_WINDOWS_PER_STUDENT="${KT_MAX_WINDOWS_PER_STUDENT:-8}"
PREP_V2_DIR="${KT_PREP_V2_DIR:-${SCRATCH_ROOT}/prepared_v2_w${MAX_SEQ_LEN}_o${CONTEXT_OVERLAP_FRAC//./p}_g${MAX_SESSION_GAP_DAYS}_c${MAX_WINDOWS_PER_STUDENT}}"
SEEDS_DIR="${PROJECT_ROOT}/runs_seeds"

cd "${CODE_DIR}"
mkdir -p "${SCRATCH_ROOT}/raw" "${PREP_V2_DIR}" "${SEEDS_DIR}"

"${PYTHON}" -c "
import torch
n = torch.cuda.device_count()
print('PyTorch:', torch.__version__, '| GPUs visible:', n)
assert torch.cuda.is_available() and n >= 4, 'Need 4 GPUs'
"

# Regenerate prepared data only if scratch was cleaned (same command and default
# split seed as run_lumi.sh, so the train/val/test/cold-item split is identical).
if [[ ! -f "${RAW_V2_SCRATCH}" ]]; then
    cp "${RAW_V2_PROJECT}" "${RAW_V2_SCRATCH}"
fi
if [[ ! -f "${PREP_V2_DIR}/sequences.jsonl.gz" ]]; then
    "${PYTHON}" prepare_sequences_v2.py \
        --source "${RAW_V2_SCRATCH}" \
        --out-dir "${PREP_V2_DIR}" \
        --min-interactions 10 \
        --max-seq-len "${MAX_SEQ_LEN}" \
        --context-overlap-frac "${CONTEXT_OVERLAP_FRAC}" \
        --max-session-gap-days "${MAX_SESSION_GAP_DAYS}" \
        --max-windows-per-student "${MAX_WINDOWS_PER_STUDENT}" \
        --cold-item-fraction 0.05
fi

COMMON=(
    --sequences "${PREP_V2_DIR}/sequences.jsonl.gz"
    --vocab "${PREP_V2_DIR}/vocab.json"
    --device cuda
    --epochs "${KT_EPOCHS:-150}"
    --patience "${KT_PATIENCE:-25}"
    --warmup-epochs "${KT_WARMUP_EPOCHS:-5}"
    --min-lr "${KT_MIN_LR:-1e-5}"
    --batch-size 256
    --max-seq-len "${MAX_SEQ_LEN}"
    --num-workers 2
    --joint-weight "${KT_JOINT_WEIGHT:-0.5}"
)
ITEM_REG_SKILL_ITEM=(
    --item-id-dropout 0.60
    --item-embed-weight-decay 0.005
)

train_seed() {
    local gpu_id="$1" variant="$2" seed="$3"
    shift 3
    local out="${SEEDS_DIR}/${variant}/seed${seed}"
    mkdir -p "${out}"
    echo "Starting ${variant} seed ${seed} on GPU ${gpu_id} (log: ${out}/train.log)"
    HIP_VISIBLE_DEVICES="${gpu_id}" \
        "${PYTHON}" train.py --variant "${variant}" --seed "${seed}" "$@" --out-dir "${out}" \
        > "${out}/train.log" 2>&1
}

train_seed 0 skill_only 43 "${COMMON[@]}" &                              P0=$!
train_seed 1 skill_only 44 "${COMMON[@]}" &                              P1=$!
train_seed 2 skill_item 43 "${COMMON[@]}" "${ITEM_REG_SKILL_ITEM[@]}" &  P2=$!
train_seed 3 skill_item 44 "${COMMON[@]}" "${ITEM_REG_SKILL_ITEM[@]}" &  P3=$!

status=0
for p in "$P0:skill_only/seed43" "$P1:skill_only/seed44" "$P2:skill_item/seed43" "$P3:skill_item/seed44"; do
    if wait "${p%%:*}"; then echo "${p##*:} finished OK."; else echo "ERROR: ${p##*:} failed" >&2; status=1; fi
done
[[ "${status}" -eq 0 ]] || exit 1

for v in skill_only skill_item; do
    "${PYTHON}" compare_tuning.py --runs-dir "${SEEDS_DIR}/${v}" --joint-weight "${KT_JOINT_WEIGHT:-0.5}"
done
printf '\nCompleted. Results are in %s\n' "${SEEDS_DIR}"
