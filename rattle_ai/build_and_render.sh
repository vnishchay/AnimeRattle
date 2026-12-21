#!/usr/bin/env bash
# AnimeRattle v3.0 One-Command Build + Render Pipeline
# Features:
#   - Content-hashed binary cache (.rattle_cache/) -> instant re-renders on config/preview/still changes
#   - Zero sed-patching: passes AR_WIDTH, AR_HEIGHT, AR_FPS, AR_SPP, AR_THREADS, AR_FRAME, AR_STRIDE at runtime
#   - --preview (fast 180x320 1-SPP stride-2 draft)
#   - --still <frame> (single PNG still frame in <1s)
#   - --spp <N>, --threads <N>, --audio <file>, --no-scale
#   - Aspect-aware Lanczos scaling (9:16 -> 1080x1920, 16:9 -> 1920x1080, 1:1 -> 1080x1080)
#   - Auto-links all v2.1 + v3.0 crates (mograph2d, mograph_v3, sdf2d_clean, math_clean,
#     assets_clean, vfx_clean, vfx_v3, biomes_clean, geo_kitbash3d, director_v3)
#
# Usage:
#   ./rattle_ai/build_and_render.sh <example.rt> <out.mp4|out.png> [width] [height] [fps] [--preview] [--still N] [--spp N] [--threads N] [--audio path] [--no-scale]
set -euo pipefail

usage() {
    echo "Usage: $0 <example.rt> <out.mp4|out.png> [width=360] [height=640] [fps=24] [--preview] [--still N] [--spp N] [--threads N] [--audio path] [--no-scale]" >&2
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

# Parse optional positional [width] [height] [fps] followed by flags
POS_IDX=0
while [[ $# -gt 0 ]]; do
    case "$1" in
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

[[ -f "$EXAMPLE" ]] || { echo "error: example not found: $EXAMPLE" >&2; exit 1; }
[[ -x "$RATTLE_BIN" ]] || { echo "error: rattle binary not found: $RATTLE_BIN" >&2; exit 1; }
[[ -f "$ENGINE" ]] || { echo "error: studio_engine.rt not found: $ENGINE" >&2; exit 1; }
[[ -d "$STDLIB" ]] || { echo "error: Rattle stdlib not found: $STDLIB" >&2; exit 1; }
command -v ffmpeg >/dev/null 2>&1 || { echo "error: ffmpeg not found" >&2; exit 1; }

EXAMPLE_ABS="$(cd "$(dirname "$EXAMPLE")" && pwd)/$(basename "$EXAMPLE")"
OUTPUT_ABS="$(mkdir -p "$(dirname "$OUTPUT")" && cd "$(dirname "$OUTPUT")" && pwd)/$(basename "$OUTPUT")"

EXTRA_CRATES=()
EXTRA_DEPS="studio_engine"
HASH_INPUTS=("$ENGINE" "$EXAMPLE_ABS")

uses_crate() {
    local name="$1"
    grep -Eq "use[[:space:]]+${name}([^A-Za-z0-9_]|$)|${name}::" "$EXAMPLE_ABS"
}

USE_MOGRAPH=0
USE_MOGRAPH_V3=0
USE_SDF2D=0
USE_MATH=0
USE_ASSETS=0
USE_VFX=0
USE_VFX_V3=0
USE_BIOMES=0
USE_BIOMES_V3=0
USE_GEO=0
USE_DIRECTOR=0
USE_FLUID_V4=0
USE_LEGO_RAIL=0
USE_LEGO_INT=0
USE_LEGO_NAT=0
USE_LEGO_PROPS=0
USE_LEGO_CITY=0
USE_LEGO_SCIFI=0
USE_LEGO_FANTASY=0
USE_LEGO_FOOD=0
USE_LEGO_VEH=0
USE_LEGO_STAGE=0
USE_LEGO_ANC=0
USE_LEGO_OCN=0
USE_LEGO_SPC=0
USE_LEGO_WW=0
USE_LEGO_FXC=0
USE_LEGO_MED=0
USE_LEGO_SPT=0
USE_LEGO_MUS=0
USE_LEGO_TCH=0
USE_LEGO_BIOX=0
USE_LEGO_CARS=0
USE_LEGO_HOUSES=0
USE_LEGO_FORTS=0
USE_LEGO_SKY=0
USE_LEGO_FLUID=0
USE_LEGO_MONU=0
USE_LEGO_MKTS=0
USE_LEGO_ROADS=0
USE_LEGO_FLORA=0
USE_LEGO_LIVING=0
USE_LEGO_AIR=0
USE_LEGO_WILD=0
USE_LEGO_CIVIC=0
USE_LEGO_ASIAN=0
USE_LEGO_FARM=0
USE_LEGO_DESARC=0
USE_LEGO_MEDPROP=0
USE_LEGO_CYBER=0

if uses_crate "mograph2d"; then USE_MOGRAPH=1; fi
if uses_crate "mograph_v3"; then USE_MOGRAPH_V3=1; fi
if uses_crate "sdf2d_clean"; then USE_SDF2D=1; fi
if uses_crate "math_clean"; then USE_MATH=1; fi
if uses_crate "assets_clean"; then USE_ASSETS=1; fi
if uses_crate "vfx_clean"; then USE_VFX=1; fi
if uses_crate "vfx_v3"; then USE_VFX_V3=1; fi
if uses_crate "biomes_clean"; then USE_BIOMES=1; fi
if uses_crate "biomes_v3"; then USE_BIOMES_V3=1; fi
if uses_crate "geo_kitbash3d"; then USE_GEO=1; fi
if uses_crate "director_v3"; then USE_DIRECTOR=1; fi
if uses_crate "fluid_v4"; then USE_FLUID_V4=1; fi
if uses_crate "lego_railroad"; then USE_LEGO_RAIL=1; fi
if uses_crate "lego_interiors"; then USE_LEGO_INT=1; fi
if uses_crate "lego_nature"; then USE_LEGO_NAT=1; fi
if uses_crate "lego_props"; then USE_LEGO_PROPS=1; fi
if uses_crate "lego_city"; then USE_LEGO_CITY=1; fi
if uses_crate "lego_scifi"; then USE_LEGO_SCIFI=1; fi
if uses_crate "lego_fantasy"; then USE_LEGO_FANTASY=1; fi
if uses_crate "lego_foodtech"; then USE_LEGO_FOOD=1; fi
if uses_crate "lego_vehicles"; then USE_LEGO_VEH=1; fi
if uses_crate "lego_stage_props"; then USE_LEGO_STAGE=1; fi
if uses_crate "lego_ancient"; then USE_LEGO_ANC=1; fi
if uses_crate "lego_ocean"; then USE_LEGO_OCN=1; fi
if uses_crate "lego_space"; then USE_LEGO_SPC=1; fi
if uses_crate "lego_wildwest"; then USE_LEGO_WW=1; fi
if uses_crate "lego_fx_comic"; then USE_LEGO_FXC=1; fi
if uses_crate "lego_medical"; then USE_LEGO_MED=1; fi
if uses_crate "lego_sports"; then USE_LEGO_SPT=1; fi
if uses_crate "lego_music"; then USE_LEGO_MUS=1; fi
if uses_crate "lego_tech"; then USE_LEGO_TCH=1; fi
if uses_crate "lego_biomes_extra"; then USE_LEGO_BIOX=1; fi
if uses_crate "lego_cars_bikes"; then USE_LEGO_CARS=1; fi
if uses_crate "lego_houses"; then USE_LEGO_HOUSES=1; fi
if uses_crate "lego_forts_palaces"; then USE_LEGO_FORTS=1; fi
if uses_crate "lego_sky_celestial"; then USE_LEGO_SKY=1; fi
if uses_crate "lego_fluid_worlds"; then USE_LEGO_FLUID=1; fi
if uses_crate "lego_monuments"; then USE_LEGO_MONU=1; fi
if uses_crate "lego_markets"; then USE_LEGO_MKTS=1; fi
if uses_crate "lego_roads_bridges"; then USE_LEGO_ROADS=1; fi
if uses_crate "lego_flora_world"; then USE_LEGO_FLORA=1; fi
if uses_crate "lego_living_world"; then USE_LEGO_LIVING=1; fi
if uses_crate "lego_aircraft_ships"; then USE_LEGO_AIR=1; fi
if uses_crate "lego_wildlife_pets"; then USE_LEGO_WILD=1; fi
if uses_crate "lego_civic_fun"; then USE_LEGO_CIVIC=1; fi
if uses_crate "lego_asian_world"; then USE_LEGO_ASIAN=1; fi
if uses_crate "lego_farm_industrial"; then USE_LEGO_FARM=1; fi
if uses_crate "lego_desert_arctic"; then USE_LEGO_DESARC=1; fi
if uses_crate "lego_medieval_props"; then USE_LEGO_MEDPROP=1; fi
if uses_crate "lego_cyber_city"; then USE_LEGO_CYBER=1; fi

if [[ "$USE_LEGO_FLUID" -eq 1 ]]; then USE_FLUID_V4=1; fi

if [[ "$USE_MOGRAPH" -eq 1 ]]; then USE_SDF2D=1; fi

add_lib() {
    local name="$1"
    local file="$SCRIPT_DIR/lib/${name}.rt"
    local deps="$2"
    EXTRA_CRATES+=("${name}=${file},${deps}")
    EXTRA_DEPS="${EXTRA_DEPS},${name}"
    HASH_INPUTS+=("$file")
}

[[ "$USE_SDF2D" -eq 1 ]]      && add_lib "sdf2d_clean"   "studio_engine,core,std"
[[ "$USE_MATH" -eq 1 ]]       && add_lib "math_clean"    "studio_engine,core,std"
[[ "$USE_ASSETS" -eq 1 ]]     && add_lib "assets_clean"  "studio_engine,core,std"
[[ "$USE_BIOMES" -eq 1 ]]     && add_lib "biomes_clean"  "studio_engine,core,std"
[[ "$USE_BIOMES_V3" -eq 1 ]]  && add_lib "biomes_v3"     "studio_engine,core,std"
[[ "$USE_VFX" -eq 1 ]]        && add_lib "vfx_clean"     "studio_engine,core,std"
[[ "$USE_VFX_V3" -eq 1 ]]     && add_lib "vfx_v3"        "studio_engine,core,std"
[[ "$USE_GEO" -eq 1 ]]        && add_lib "geo_kitbash3d" "studio_engine,core,std"
[[ "$USE_DIRECTOR" -eq 1 ]]   && add_lib "director_v3"   "studio_engine,core,std"
[[ "$USE_FLUID_V4" -eq 1 ]]   && add_lib "fluid_v4"      "studio_engine,core,std"
[[ "$USE_LEGO_RAIL" -eq 1 ]]  && add_lib "lego_railroad" "studio_engine,core,std"
[[ "$USE_LEGO_INT" -eq 1 ]]   && add_lib "lego_interiors" "studio_engine,core,std"
[[ "$USE_LEGO_NAT" -eq 1 ]]   && add_lib "lego_nature"   "studio_engine,core,std"
[[ "$USE_LEGO_PROPS" -eq 1 ]] && add_lib "lego_props"    "studio_engine,core,std"
[[ "$USE_LEGO_CITY" -eq 1 ]]    && add_lib "lego_city"        "studio_engine,core,std"
[[ "$USE_LEGO_SCIFI" -eq 1 ]]   && add_lib "lego_scifi"       "studio_engine,core,std"
[[ "$USE_LEGO_FANTASY" -eq 1 ]] && add_lib "lego_fantasy"     "studio_engine,core,std"
[[ "$USE_LEGO_FOOD" -eq 1 ]]    && add_lib "lego_foodtech"    "studio_engine,core,std"
[[ "$USE_LEGO_VEH" -eq 1 ]]     && add_lib "lego_vehicles"    "studio_engine,core,std"
[[ "$USE_LEGO_STAGE" -eq 1 ]]   && add_lib "lego_stage_props" "studio_engine,core,std"
[[ "$USE_LEGO_ANC" -eq 1 ]]     && add_lib "lego_ancient"     "studio_engine,core,std"
[[ "$USE_LEGO_OCN" -eq 1 ]]     && add_lib "lego_ocean"       "studio_engine,core,std"
[[ "$USE_LEGO_SPC" -eq 1 ]]     && add_lib "lego_space"       "studio_engine,core,std"
[[ "$USE_LEGO_WW" -eq 1 ]]      && add_lib "lego_wildwest"     "studio_engine,core,std"
[[ "$USE_LEGO_FXC" -eq 1 ]]     && add_lib "lego_fx_comic"     "studio_engine,core,std"
[[ "$USE_LEGO_MED" -eq 1 ]]     && add_lib "lego_medical"      "studio_engine,core,std"
[[ "$USE_LEGO_SPT" -eq 1 ]]     && add_lib "lego_sports"       "studio_engine,core,std"
[[ "$USE_LEGO_MUS" -eq 1 ]]     && add_lib "lego_music"        "studio_engine,core,std"
[[ "$USE_LEGO_TCH" -eq 1 ]]     && add_lib "lego_tech"         "studio_engine,core,std"
[[ "$USE_LEGO_BIOX" -eq 1 ]]    && add_lib "lego_biomes_extra" "studio_engine,core,std"
[[ "$USE_LEGO_CARS" -eq 1 ]]    && add_lib "lego_cars_bikes"   "studio_engine,core,std"
[[ "$USE_LEGO_HOUSES" -eq 1 ]]  && add_lib "lego_houses"       "studio_engine,core,std"
[[ "$USE_LEGO_FORTS" -eq 1 ]]   && add_lib "lego_forts_palaces" "studio_engine,core,std"
[[ "$USE_LEGO_SKY" -eq 1 ]]     && add_lib "lego_sky_celestial" "studio_engine,core,std"
[[ "$USE_LEGO_FLUID" -eq 1 ]]   && add_lib "lego_fluid_worlds" "studio_engine,fluid_v4,core,std"
[[ "$USE_LEGO_MONU" -eq 1 ]]    && add_lib "lego_monuments"    "studio_engine,core,std"
[[ "$USE_LEGO_MKTS" -eq 1 ]]    && add_lib "lego_markets"      "studio_engine,core,std"
[[ "$USE_LEGO_ROADS" -eq 1 ]]   && add_lib "lego_roads_bridges" "studio_engine,core,std"
[[ "$USE_LEGO_FLORA" -eq 1 ]]   && add_lib "lego_flora_world"  "studio_engine,core,std"
[[ "$USE_LEGO_LIVING" -eq 1 ]]  && add_lib "lego_living_world" "studio_engine,core,std"
[[ "$USE_LEGO_AIR" -eq 1 ]]     && add_lib "lego_aircraft_ships" "studio_engine,core,std"
[[ "$USE_LEGO_WILD" -eq 1 ]]    && add_lib "lego_wildlife_pets"  "studio_engine,core,std"
[[ "$USE_LEGO_CIVIC" -eq 1 ]]   && add_lib "lego_civic_fun"      "studio_engine,core,std"
[[ "$USE_LEGO_ASIAN" -eq 1 ]]   && add_lib "lego_asian_world"    "studio_engine,core,std"
[[ "$USE_LEGO_FARM" -eq 1 ]]    && add_lib "lego_farm_industrial" "studio_engine,core,std"
[[ "$USE_LEGO_DESARC" -eq 1 ]]  && add_lib "lego_desert_arctic"  "studio_engine,core,std"
[[ "$USE_LEGO_MEDPROP" -eq 1 ]] && add_lib "lego_medieval_props" "studio_engine,core,std"
[[ "$USE_LEGO_CYBER" -eq 1 ]]   && add_lib "lego_cyber_city"     "studio_engine,core,std"
[[ "$USE_MOGRAPH" -eq 1 ]]    && add_lib "mograph2d"     "studio_engine,sdf2d_clean,core,std"
[[ "$USE_MOGRAPH_V3" -eq 1 ]] && add_lib "mograph_v3"    "studio_engine,core,std"

BUILD_HASH="$(sha256sum "${HASH_INPUTS[@]}" | sha256sum | awk '{print substr($1,1,16)}')"
BASE_NAME="$(basename "$EXAMPLE_ABS" .rt)"
BIN="$CACHE_DIR/${BASE_NAME}_${BUILD_HASH}"

if [[ ! -x "$BIN" ]]; then
    echo "[build] compiling $BASE_NAME -> cache ($BUILD_HASH)" >&2
    "$RATTLE_BIN" build --unproved -O3 \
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
        "film=$EXAMPLE_ABS,$EXTRA_DEPS,core,std" >&2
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

if [[ "$STILL_FRAME" -ge 0 || "$OUTPUT_ABS" == *.png ]]; then
    [[ "$STILL_FRAME" -ge 0 ]] || export AR_FRAME=0
    echo "[render-still] frame=$AR_FRAME (${WIDTH}x${HEIGHT} @ ${SPP}spp) -> $OUTPUT_ABS" >&2
    "$BIN" | ffmpeg -v error -y -nostdin \
        -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$FPS" -i - \
        -frames:v 1 -vf "$VF_SCALE" "$OUTPUT_ABS"
else
    OUT_FPS="$FPS"
    if [[ "$STRIDE" -gt 1 ]]; then
        OUT_FPS="$(python3 -c "print(max(1, round($FPS / $STRIDE, 2)))")"
    fi
    PRESET="medium"
    [[ "$PREVIEW" -eq 1 ]] && PRESET="ultrafast"
    echo "[render] streaming (${WIDTH}x${HEIGHT} @ ${SPP}spp, stride=${STRIDE}, threads=${THREADS}) -> $OUTPUT_ABS" >&2
    if [[ -n "$AUDIO_FILE" && -f "$AUDIO_FILE" ]]; then
        "$BIN" | ffmpeg -v error -y -nostdin \
            -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$OUT_FPS" -i - \
            -i "$AUDIO_FILE" \
            -vf "$VF_SCALE" \
            -c:v libx264 -preset "$PRESET" -crf 16 -pix_fmt yuv420p \
            -c:a aac -b:a 192k -shortest -movflags +faststart \
            "$OUTPUT_ABS"
    else
        "$BIN" | ffmpeg -v error -y -nostdin \
            -f rawvideo -pix_fmt rgb24 -s "${WIDTH}x${HEIGHT}" -r "$OUT_FPS" -i - \
            -vf "$VF_SCALE" \
            -c:v libx264 -preset "$PRESET" -crf 16 -pix_fmt yuv420p \
            -movflags +faststart -an \
            "$OUTPUT_ABS"
    fi
fi

[[ -s "$OUTPUT_ABS" ]] || { echo "error: ffmpeg produced no output" >&2; exit 1; }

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

echo "[done] $OUTPUT_ABS" >&2
