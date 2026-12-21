#!/usr/bin/env bash
# AnimeRattle v4.1 One-Command Build + Render Pipeline
# Features:
#   - Content-hashed binary cache (.rattle_cache/) -> instant re-renders on config/preview/still changes
#   - Zero sed-patching: passes AR_WIDTH, AR_HEIGHT, AR_FPS, AR_SPP, AR_THREADS, AR_FRAME, AR_STRIDE at runtime
#   - --preview (fast 180x320 1-SPP stride-2 draft)
#   - --still <frame> (single PNG still frame in <1s)
#   - --storyboard <N> (render N evenly-spaced keyframe stills & stitch labeled contact sheet)
#   - --spp <N>, --threads <N>, --audio <file>, --overlay-spec <cues.json>, --no-scale
#   - --autofix (auto-rewrite Rust-isms: for..in -> while, missing imports, int->f64)
#   - --lint (run tools/lint_rattle_module.py before compiling)
#   - --qa (run automated tools/frame_qa.py check on output)
#   - Dynamic auto-discovery of all crates in rattle_ai/lib/*.rt
#
# Usage:
#   ./rattle_ai/build_and_render.sh <example.rt> <out.mp4|out.png|out.jpg> [width] [height] [fps] [flags...]
set -euo pipefail

usage() {
    echo "Usage: $0 <example.rt> <out.mp4|out.png|out.jpg> [width=360] [height=640] [fps=24] [--gpu] [--preview] [--still N] [--storyboard N] [--spp N] [--threads N] [--audio path] [--overlay-spec cues.json] [--first-light | --lookdev [--hero-frame N]] [--autofix] [--lint] [--qa] [--no-scale]" >&2
    exit 2
}

[[ $# -ge 2 ]] || usage

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RATTLE_BIN="${RATTLE_BIN:-$REPO_ROOT/bin/rattle}"
STDLIB="${RATTLE_STDLIB:-$REPO_ROOT/stdlib}"
ENGINE="$SCRIPT_DIR/studio_engine.rt"
CACHE_DIR="$REPO_ROOT/.rattle_cache"
mkdir -p "$CACHE_DIR"

EXAMPLE="$1"
OUTPUT="$2"
shift 2

WIDTH=360
HEIGHT=640
FPS=24
SPP=4
THREADS="${AR_THREADS:-8}"
PREVIEW=0
STILL_FRAME=-1
STRIDE=1
AUDIO_FILE=""
OVERLAY_SPEC=""
NO_SCALE=0
AUTOFIX=0
RUN_LINT=0
STORYBOARD_N=0
RUN_QA=0
FIRST_LIGHT=0
LOOKDEV=0
USE_GPU="${AR_GPU:-0}"
HERO_ARGS=()

# Parse optional positional [width] [height] [fps] followed by flags
POS_IDX=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --gpu)
            USE_GPU=1
            shift
            ;;
        --first-light)
            FIRST_LIGHT=1
            shift
            ;;
        --hero-frame)
            [[ "${2:-}" =~ ^[0-9]+$ ]] || { echo 'error: --hero-frame needs a nonnegative index' >&2; exit 2; }
            HERO_ARGS+=(--hero-frame "$2")
            shift 2
            ;;
        --lookdev)
            FIRST_LIGHT=1
            LOOKDEV=1
            shift
            ;;
        --preview)
            PREVIEW=1
            WIDTH=180
            HEIGHT=320
            SPP=1
            STRIDE=2
            shift
            ;;
        --still)
            STILL_FRAME="${2:-0}"
            shift 2
            ;;
        --storyboard)
            STORYBOARD_N="${2:-4}"
            shift 2
            ;;
        --spp)
            SPP="${2:-4}"
            shift 2
            ;;
        --threads)
            THREADS="${2:-8}"
            shift 2
            ;;
        --stride)
            STRIDE="${2:-1}"
            shift 2
            ;;
        --audio)
            AUDIO_FILE="${2:-}"
            shift 2
            ;;
        --overlay-spec)
            OVERLAY_SPEC="${2:-}"
            shift 2
            ;;
        --no-scale)
            NO_SCALE=1
            shift
            ;;
        --autofix)
            AUTOFIX=1
            shift
            ;;
        --lint)
            RUN_LINT=1
            shift
            ;;
        --qa)
            RUN_QA=1
            shift
            ;;
        -h|--help)
            usage
            ;;
        *)
            if [[ "$POS_IDX" -eq 0 ]]; then WIDTH="$1"; POS_IDX=1
            elif [[ "$POS_IDX" -eq 1 ]]; then HEIGHT="$1"; POS_IDX=2
            elif [[ "$POS_IDX" -eq 2 ]]; then FPS="$1"; POS_IDX=3
            else echo "error: unexpected arg: $1" >&2; usage
            fi
            shift
            ;;
    esac
done

if (( ${#HERO_ARGS[@]} && !LOOKDEV )); then
    echo 'error: --hero-frame requires --lookdev' >&2
    exit 2
fi
if (( FIRST_LIGHT )); then
    if (( PREVIEW || STORYBOARD_N || STRIDE != 1 )); then
        echo 'error: use --lookdev for proofs or --first-light for uninterrupted final frames' >&2
        exit 2
    fi
    if (( POS_IDX == 0 )); then WIDTH=1080; HEIGHT=1920; fi
    if (( WIDTH < 8 || HEIGHT < 8 || WIDTH % 2 || HEIGHT % 2 || POS_IDX == 1 )); then
        echo 'error: supply both native dimensions as even numbers >= 8' >&2
        exit 2
    fi
    if (( LOOKDEV )); then
        [[ "$OUTPUT" == *.jpg && "$STILL_FRAME" == -1 ]] || { echo 'error: --lookdev expects an output.jpg' >&2; exit 2; }
    elif [[ "$OUTPUT" == *.png ]]; then
        if (( STILL_FRAME < 0 )); then STILL_FRAME=0; fi
        if (( SPP < 8 )); then SPP=8; fi
    elif [[ "$OUTPUT" != *.mp4 || "$STILL_FRAME" != -1 ]]; then
        echo 'error: --first-light expects .mp4 or .png' >&2
        exit 2
    fi
    if (( SPP < 4 )); then SPP=4; fi
    for input in "$AUDIO_FILE" "$OVERLAY_SPEC"; do
        [[ -z "$input" || -s "$input" ]] || { echo "error: missing input: $input" >&2; exit 2; }
    done
    NO_SCALE=1
    RUN_QA=1
fi

[[ -f "$EXAMPLE" ]] || { echo "error: example not found: $EXAMPLE" >&2; exit 1; }
[[ -x "$RATTLE_BIN" ]] || { echo "error: rattle binary not found: $RATTLE_BIN" >&2; exit 1; }
[[ -f "$ENGINE" ]] || { echo "error: studio_engine.rt not found: $ENGINE" >&2; exit 1; }
[[ -d "$STDLIB" ]] || { echo "error: Rattle stdlib not found: $STDLIB" >&2; exit 1; }
command -v ffmpeg >/dev/null 2>&1 || { echo "error: ffmpeg not found" >&2; exit 1; }

EXAMPLE_ABS="$(cd "$(dirname "$EXAMPLE")" && pwd)/$(basename "$EXAMPLE")"
OUTPUT_ABS="$(mkdir -p "$(dirname "$OUTPUT")" && cd "$(dirname "$OUTPUT")" && pwd)/$(basename "$OUTPUT")"

if [[ "$AUTOFIX" -eq 1 && -f "$REPO_ROOT/tools/rattle_autofix.py" ]]; then
    SRC_HASH="$(sha256sum "$EXAMPLE_ABS" | awk '{print substr($1,1,12)}')"
    FIXED_RT="$CACHE_DIR/$(basename "$EXAMPLE_ABS" .rt)_autofix_${SRC_HASH}.rt"
    python3 "$REPO_ROOT/tools/rattle_autofix.py" "$EXAMPLE_ABS" --output "$FIXED_RT"
    EXAMPLE_ABS="$FIXED_RT"
fi

if [[ "$RUN_LINT" -eq 1 && -f "$REPO_ROOT/tools/lint_rattle_module.py" ]]; then
    python3 "$REPO_ROOT/tools/lint_rattle_module.py" "$EXAMPLE_ABS" >&2
fi

EXTRA_CRATES=()
EXTRA_DEPS="studio_engine"
HASH_INPUTS=("$ENGINE" "$EXAMPLE_ABS")

uses_crate() {
    local name="$1"
    grep -Eq "use[[:space:]]+${name}([^A-Za-z0-9_]|$)|${name}::" "$EXAMPLE_ABS"
}

# Dynamically discover & auto-link any library crate in rattle_ai/lib/*.rt
declare -A LIB_USED=()
for lib_path in "$SCRIPT_DIR"/lib/*.rt; do
    [[ -f "$lib_path" ]] || continue
    lib_name="$(basename "$lib_path" .rt)"
    if uses_crate "$lib_name"; then
        LIB_USED["$lib_name"]=1
    fi
done

# Known transitive crate dependencies
[[ -n "${LIB_USED[lego_fluid_worlds]:-}" ]] && LIB_USED["fluid_v4"]=1
[[ -n "${LIB_USED[mograph2d]:-}" ]] && LIB_USED["sdf2d_clean"]=1

add_lib() {
    local name="$1"
    local file="$SCRIPT_DIR/lib/${name}.rt"
    local deps="$2"
    EXTRA_CRATES+=("${name}=${file},${deps}")
    EXTRA_DEPS="${EXTRA_DEPS},${name}"
    HASH_INPUTS+=("$file")
}

# Link base dependency crates first if needed
[[ -n "${LIB_USED[sdf2d_clean]:-}" ]] && add_lib "sdf2d_clean" "studio_engine,core,std"
[[ -n "${LIB_USED[fluid_v4]:-}" ]]    && add_lib "fluid_v4"    "studio_engine,core,std"

# Link all remaining discovered crates in deterministic sorted order
for lib_path in "$SCRIPT_DIR"/lib/*.rt; do
    [[ -f "$lib_path" ]] || continue
    lib_name="$(basename "$lib_path" .rt)"
    [[ -n "${LIB_USED[$lib_name]:-}" ]] || continue
    [[ "$lib_name" == "sdf2d_clean" || "$lib_name" == "fluid_v4" ]] && continue
    if [[ "$lib_name" == "lego_fluid_worlds" ]]; then
        add_lib "$lib_name" "studio_engine,fluid_v4,core,std"
    elif [[ "$lib_name" == "mograph2d" ]]; then
        add_lib "$lib_name" "studio_engine,sdf2d_clean,core,std"
    else
        add_lib "$lib_name" "studio_engine,core,std"
    fi
done

BUILD_HASH="$(sha256sum "${HASH_INPUTS[@]}" | sha256sum | awk '{print substr($1,1,16)}')"
BASE_NAME="$(basename "$EXAMPLE_ABS" .rt)"
BIN="$CACHE_DIR/${BASE_NAME}_${BUILD_HASH}"

if [[ ! -x "$BIN" ]]; then
    echo "[build] compiling $BASE_NAME -> cache ($BUILD_HASH)" >&2
    BUILD_LOG="$(mktemp)"
    if ! "$RATTLE_BIN" build --unproved -O3 \
        --crate-name film \
        --output "$BIN" \
        --library-crates core,os,access,heap,global,alloc,std \
        "core=$STDLIB/core/src/lib.rt" \
        "os=$STDLIB/os/src/lib.rt,core" \
        "access=$STDLIB/access/src/lib.rt,core,os" \
        "heap=$STDLIB/heap/src/lib.rt,core,os" \
        "global=$STDLIB/global/src/lib.rt,core,os,heap" \
        "alloc=$STDLIB/alloc/src/lib.rt,core,global" \
        "std=$STDLIB/std/src/lib.rt,core,os,access,heap,global,alloc" \
        "studio_engine=$ENGINE,core,std" \
        "${EXTRA_CRATES[@]}" \
        "film=$EXAMPLE_ABS,$EXTRA_DEPS,core,std" >"$BUILD_LOG" 2>&1; then
        cat "$BUILD_LOG" >&2
        echo "" >&2
        echo "[rattle-hints] Actionable fix suggestions:" >&2
        if grep -qiE "expected.*f64|type mismatch.*int|cannot.*f64" "$BUILD_LOG"; then
            echo "  - Float literal mismatch: write 0.0 / 1.0 (not 0 / 1) for f64 args, or re-run with --autofix." >&2
        fi
        if grep -qiE "unexpected token.*\.\.|for.*in" "$BUILD_LOG"; then
            echo "  - Range loop error: Rattle requires while loops instead of for i in 0..n, or re-run with --autofix." >&2
        fi
        if grep -qiE "nothing named|undefined|unresolved|not found|unknown.*ident|cannot find" "$BUILD_LOG"; then
            echo "  - Missing import: re-run with --autofix to auto-inject use studio_engine::... and use lego_*::...." >&2
        fi
        if grep -qiE "moved value|use of moved|Camera" "$BUILD_LOG"; then
            echo "  - Camera is not Copy: chain Camera::perspective(...).with_position(...).with_target(...) in one expression." >&2
        fi
        if [[ "$AUTOFIX" -eq 0 ]]; then
            echo "  - Tip: try re-running with --autofix or authoring via tools/scene_compiler.py (JSON -> .rt)." >&2
        fi
        rm -f "$BUILD_LOG"
        exit 1
    fi
    cat "$BUILD_LOG" >&2
    rm -f "$BUILD_LOG"
else
    echo "[build] cache hit: $BIN" >&2
fi

# Determine aspect-aware output scale
VF_SCALE="setsar=1"
if [[ "$NO_SCALE" -eq 0 ]]; then
    if [[ "$HEIGHT" -gt "$WIDTH" ]]; then
        VF_SCALE="scale=1080:1920:flags=lanczos,setsar=1"
    elif [[ "$WIDTH" -gt "$HEIGHT" ]]; then
        VF_SCALE="scale=1920:1080:flags=lanczos,setsar=1"
    else
        VF_SCALE="scale=1080:1080:flags=lanczos,setsar=1"
    fi
fi

export AR_WIDTH="$WIDTH"
export AR_HEIGHT="$HEIGHT"
export AR_FPS="$FPS"
export AR_SPP="$SPP"
export AR_THREADS="$THREADS"
export AR_PREVIEW="$PREVIEW"
export AR_FRAME="$STILL_FRAME"
export AR_STRIDE="$STRIDE"

GPU_BIN="$REPO_ROOT/native/gpu/ar_gpu_render"
if [[ "$USE_GPU" -eq 1 ]]; then
    if [[ ! -x "$GPU_BIN" || "$REPO_ROOT/native/gpu/ar_gpu_render.c" -nt "$GPU_BIN" ]]; then
        echo "[gpu] compiling native OpenCL renderer -> $GPU_BIN" >&2
        gcc -O3 -Wall -o "$GPU_BIN" "$REPO_ROOT/native/gpu/ar_gpu_render.c" -lOpenCL -lm
    fi
fi

run_stream() {
    if [[ "$USE_GPU" -eq 1 ]]; then
        AR_GPU_DUMP=1 "$BIN" | "$GPU_BIN"
    else
        "$BIN"
    fi
}

if (( FIRST_LIGHT )); then
    DESTINATION="$OUTPUT_ABS"
    BOARD="${DESTINATION%.*}.review.jpg"
    STAGE="$(mktemp -d "$(dirname "$DESTINATION")/.first-light-stage.XXXXXX")"
    trap 'rm -f "$STAGE"/candidate.{mp4,png} "$STAGE"/candidate.raw_pre_overlay.{mp4,png}; rmdir "$STAGE" 2>/dev/null || true' EXIT
    OUTPUT_ABS="$STAGE/candidate.${DESTINATION##*.}"
    OPTIONS=("${HERO_ARGS[@]}")
    if (( LOOKDEV )); then BOARD="$DESTINATION"; OPTIONS+=(--proof-only); fi
    if [[ "$USE_GPU" -eq 1 ]]; then OPTIONS+=(--gpu); fi
    if [[ -n "$AUDIO_FILE" ]]; then OPTIONS+=(--audio "$AUDIO_FILE"); fi
    if [[ -n "$OVERLAY_SPEC" ]]; then OPTIONS+=(--cues "$OVERLAY_SPEC"); fi
    python3 "$REPO_ROOT/tools/quality_render.py" "$BIN" "$EXAMPLE_ABS" "$OUTPUT_ABS" "$BOARD" \
        "$WIDTH" "$HEIGHT" "$FPS" "$SPP" "$THREADS" --still "$STILL_FRAME" "${OPTIONS[@]}"
    if (( LOOKDEV )); then exit 0; fi
elif [[ "$STORYBOARD_N" -gt 0 ]]; then
    TOTAL_F="$(grep -Eo 'MOVIE_FRAMES[^=]*=\s*[0-9]+' "$EXAMPLE_ABS" | grep -Eo '[0-9]+' | head -n1 || true)"
    [[ -n "$TOTAL_F" && "$TOTAL_F" -gt 0 ]] || TOTAL_F=96
    SB_TMP="$(mktemp -d)"
    SB_FRAMES=()
    SB_LABELS=()
    echo "[storyboard] rendering $STORYBOARD_N keyframes out of $TOTAL_F (${WIDTH}x${HEIGHT} @ ${SPP}spp)" >&2
    for (( idx=0; idx<STORYBOARD_N; idx++ )); do
        if [[ "$STORYBOARD_N" -eq 1 ]]; then
            FNUM=0
        else
            FNUM=$(( idx * (TOTAL_F - 1) / (STORYBOARD_N - 1) ))
        fi
        TSEC="$(python3 -c "print(f'{$FNUM / $FPS:.2f}s')")"
        FPNG="$SB_TMP/sb_${idx}.png"
        AR_FRAME="$FNUM" run_stream | ffmpeg -v error -y -nostdin \
            -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$FPS" -i - \
            -frames:v 1 "$FPNG"
        SB_FRAMES+=("$FPNG")
        SB_LABELS+=("f${FNUM} (${TSEC})")
    done
    python3 "$REPO_ROOT/tools/frame_qa.py" --contact-sheet "$OUTPUT_ABS" --frames "${SB_FRAMES[@]}" --labels "${SB_LABELS[@]}"
    rm -rf "$SB_TMP"
elif [[ "$STILL_FRAME" -ge 0 || "$OUTPUT_ABS" == *.png ]]; then
    [[ "$STILL_FRAME" -ge 0 ]] || export AR_FRAME=0
    echo "[render-still] frame=$AR_FRAME (${WIDTH}x${HEIGHT} @ ${SPP}spp, gpu=${USE_GPU}) -> $OUTPUT_ABS" >&2
    run_stream | ffmpeg -v error -y -nostdin \
        -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$FPS" -i - \
        -frames:v 1 -vf "$VF_SCALE" "$OUTPUT_ABS"
else
    OUT_FPS="$FPS"
    if [[ "$STRIDE" -gt 1 ]]; then
        OUT_FPS="$(python3 -c "print(max(1, round($FPS / $STRIDE, 2)))")"
    fi
    PRESET="medium"
    [[ "$PREVIEW" -eq 1 ]] && PRESET="ultrafast"
    echo "[render] streaming (${WIDTH}x${HEIGHT} @ ${SPP}spp, stride=${STRIDE}, threads=${THREADS}, gpu=${USE_GPU}) -> $OUTPUT_ABS" >&2
    if [[ -n "$AUDIO_FILE" && -f "$AUDIO_FILE" ]]; then
        run_stream | ffmpeg -v error -y -nostdin \
            -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$OUT_FPS" -i - \
            -i "$AUDIO_FILE" \
            -vf "$VF_SCALE" \
            -c:v libx264 -preset "$PRESET" -crf 16 -pix_fmt yuv420p \
            -c:a aac -b:a 192k -shortest -movflags +faststart \
            "$OUTPUT_ABS"
    else
        run_stream | ffmpeg -v error -y -nostdin \
            -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$OUT_FPS" -i - \
            -vf "$VF_SCALE" \
            -c:v libx264 -preset "$PRESET" -crf 16 -pix_fmt yuv420p \
            -movflags +faststart -an \
            "$OUTPUT_ABS"
    fi
fi

[[ -s "$OUTPUT_ABS" ]] || { echo "error: render produced no output" >&2; exit 1; }

if [[ -n "$OVERLAY_SPEC" && -f "$OVERLAY_SPEC" && -f "$REPO_ROOT/tools/native_1080p_overlay.py" ]]; then
    RAW_TMP="${OUTPUT_ABS}.raw_pre_overlay.${OUTPUT_ABS##*.}"
    mv "$OUTPUT_ABS" "$RAW_TMP"
    if [[ "$OUTPUT_ABS" == *.png ]]; then
        FRAME_TIME="$(python3 -c "print(round(max(0, ${AR_FRAME:-0}) / ${FPS}, 4))")"
        echo "[overlay-1080p] compositing crisp native 1080x1920 TrueType overlay @ t=${FRAME_TIME}s" >&2
        python3 "$REPO_ROOT/tools/native_1080p_overlay.py" --in-png "$RAW_TMP" --out "$OUTPUT_ABS" --cues "$OVERLAY_SPEC" --time "$FRAME_TIME"
    else
        echo "[overlay-1080p] compositing crisp native 1080x1920 TrueType overlays onto MP4" >&2
        python3 "$REPO_ROOT/tools/native_1080p_overlay.py" --in-mp4 "$RAW_TMP" --out "$OUTPUT_ABS" --cues "$OVERLAY_SPEC"
    fi
    rm -f "$RAW_TMP"
fi

if [[ "$RUN_QA" -eq 1 && -f "$REPO_ROOT/tools/frame_qa.py" ]]; then
    python3 "$REPO_ROOT/tools/frame_qa.py" --check "$OUTPUT_ABS"
fi

if (( FIRST_LIGHT )); then
    if [[ "$OUTPUT_ABS" == *.mp4 ]]; then
        python3 "$REPO_ROOT/tools/quality_verify.py" "$OUTPUT_ABS" "${BOARD%.*}.json" "$AUDIO_FILE"
    fi
    mv -f "$OUTPUT_ABS" "$DESTINATION"
    OUTPUT_ABS="$DESTINATION"
fi
echo "[done] $OUTPUT_ABS" >&2
