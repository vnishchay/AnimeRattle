# First Light

Five seconds from Anantaketu's encounter with the lamp. The camera travels from the lake to the cobra's face in one uninterrupted take.

## Play and inspect

- First-Light.mp4 contains 120 frames at 24 fps, 1080 × 1920, H.264 with AAC sound.
- First-Light.png is an independent eight-sample exposure of frame 8.
- Comparison.jpg pairs the earlier poster with this exposure. Continuity.jpg samples the final video.

## Reproduce the shot

Extract the monsoon folder at the AnimeRattle root. This scene uses the native studio_engine version with Scene.register_obj_mtl and the fluid_v4 library. Render on Linux with the project's bin/rattle, standard library, FFmpeg and Python 3 with Pillow. For a source-only checkout, run `bash monsoon/assets.sh` first to build the meshes, surface maps and sound using NumPy and SciPy. The source archive already contains these assets.

```sh
bash monsoon/test.sh
bash monsoon/render.sh
python3 monsoon/check.py
rattle_ai/build_and_render.sh monsoon/first_light.rt monsoon/First-Light.png 1080 1920 24 --spp 8 --still 8 --no-scale --qa
```

The preview script creates two temporary frames and a contact sheet with ImageMagick. AnimeRattle renders every frame. The production render uses four samples per pixel, 9 concurrent frames, no denoising and no upscaling. Reduce the thread count in render.sh on machines with limited memory. check.py verifies stream metadata, decodes both streams, looks for repeated frames and generates the continuity sheet.

## Art and movement

- first_light.rt sets the light, lens and motion. The rig poses a local mesh, rotates the head before the hood, flares the ribs, and anchors the base. The tongue retracts behind the lip. The taste material's 0.013 metalness identifies the tongue triangles to the rig.
- sculpt.py builds the closed jaw, hood, iris and scales. It also generates the ARX surface maps and sky. The gold and black markings are part of this fictional cobra's design.
- highlands.py builds layered mountains with slope-dependent snow, boulders and cedars. temple.py builds the ghat and oil lamp.
- FluidGrid simulates local waves around the cobra and lamp. Distant water uses the AnimeRattle wave shader. Marigold petals follow the sampled local height field.
- sound.py combines a struck bell, lake ambience, breath and the repository's procedural effects. No narration or captions are used in this shot.

The sky is a procedural texture. The mountains, shrine, serpent, lamp and lake are geometry. Fine scale relief uses texture-derived bump shading. The look remains stylized, particularly the iris, snowline and reflections.

## Checkpointed render

For this delivery, the continuous render was interrupted and all 120 frames were rendered again with the same compiled AnimeRattle binary and AR_FRAME. The final mux uses the same encoding settings as build_and_render.sh. For this path run test.sh, take the compiled first_light binary path shown by the build, then run the following from the repository root. Allow 750 MB for the temporary frame cache.

```sh
PYTHONHASHSEED=17 python3 monsoon/sound.py
python3 monsoon/frames.py .rattle_cache/first_light_f43ac36ff26c1c3b /tmp/first-light-frames 0 120
python3 tools/frame_qa.py --check monsoon/First-Light.mp4 --samples 12
python3 monsoon/check.py
```

The binary hash in this example depends on the local engine and script version. Substitute your exact build path when it differs. Repeating the command resumes at missing frames. Use a new cache directory after changing the scene or assets. Set WORKERS to reduce parallelism. To verify the supplied asset set run `sha256sum -c assets.sha256` inside monsoon.
