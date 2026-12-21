# First Light production guide

[Compare the two renders](../monsoon/Comparison.jpg) · [Inspect the eight-sample still](../monsoon/First-Light.png) · [Study the animated scene](../monsoon/first_light.rt)

## Why the earlier film looked different

The earlier film used a collection of rounded shapes for Ketu's head. The cheek, jaw, eyes and gold decorations read as separate objects. The model had little surface variation, the pose mostly moved as one piece and the river used colored mesh strips. The film passed checks for exposure and a readable media stream. Those checks could never tell whether the cobra looked alive.

First Light was a five-second shot with time for multiple modeling and camera passes. These choices did most of the work.

| Direction | How to reproduce it | What to inspect |
| --- | --- | --- |
| Start with anatomy | Sculpt a continuous silhouette with distinct planes for the skull, throat and flared ribs. Keep the mouth crease in the head surface. | Check the eye socket, nostril, jaw and lip from the final lens at full size. |
| Give materials different jobs | Author UVs and separate MTL assignments for skin, wet eyes, metal and stone. Use ARX color maps. Start with 0.57 bump strength on the scales. | Look for pinching at the snout, seams, stretched scales and exaggerated highlights. |
| Stage for depth | Place a small foreground lamp, a dominant midground subject and distant ridges with height fog. Keep recognizable silhouettes separated. | Scrub through the move. The flag must stay clear of the jaw and the tongue must remain inside frame. |
| Keep a point of contact | Pin the spine at the waterline. Rotate the head, let the ribs follow, then relax. Drive the nearby ripples with FluidGrid and sample their height for floating objects. | Check for sliding, hovering, rigid motion and mismatched reflection timing. |
| Design the light | Use the warm key, opposing rim and cooler sky fill as a starting point. Match the fog, sky and exposure to the location. Aim focus at the subject. | Read the eyes against shadow, the silhouette against snow and the flame against water. |
| Spend samples after the design works | Review every shot first. Inspect a native 8-sample still. Finish at native size with at least 4 samples per pixel, no scaling. | Zoom into the face, place captions, inspect between poses, then decode the final video. |

## Run a material study

Run from the repo root with Python 3.10+, Pillow, FFmpeg, FFprobe and the AnimeRattle compiler. The sample assets can be regenerated with NumPy and SciPy. The first command is needed on a fresh checkout without the generated OBJ and ARX files.

```bash
bash monsoon/assets.sh
python3 tools/produce_short.py --manifest monsoon/lighting.json --out-dir renders/study --lookdev
rattle_ai/build_and_render.sh renders/study/lighting.rt renders/study/hero.png --first-light --still 23
python3 tools/produce_short.py --manifest monsoon/lighting.json --out-dir renders/study --first-light
```

The sample JSON demonstrates materials, lights and camera movement. The original performance uses a custom Rattle deformation rig, lamp and sound cues. To reproduce that performance, run these commands after generating assets.

```bash
rattle_ai/build_and_render.sh monsoon/first_light.rt renders/ketu.jpg --lookdev
rattle_ai/build_and_render.sh monsoon/first_light.rt renders/ketu.mp4 --first-light --audio monsoon/lake.wav
```

## Use it for another production

Set the JSON manifest's top-level `"quality": "first_light"` or pass `--first-light` to produce_short.py. Use `--lookdev` first to review the resulting shot sheet and JSON. The profile leaves the existing fast path available for drafts. Native dimensions default to 1080 × 1920. Specify both dimensions for another format, for example `--width 1920 --height 1080`. The manifest fps drives compilation and rendering unless overridden.

- The compiler applies `first_light(&mut scene)` from [the lighting library](lib/first_light.rt) before shot overrides. Use `sun`, `fog`, `bloom`, `sky_texture`, `sky_exposure`, and `camera.aperture` to tune it. The aperture default is 0.0021 scene units. Set it to zero for a pinhole camera.
- For `obj_meshes`, `material: "auto"` preserves authored MTL when the OBJ declares it. Explicit color, roughness, metallic, pattern or glass overrides select the existing single-material path. Set `material: "mtl"` to force authored materials. Use `yaw` and `yaw_end` in radians, `pos_end` and `easing` for movement. Instances of one mesh share a bump value per shot.
- For raw Rattle, the build flags control rendering and QA. Choose the light rig in the scene with `use first_light::{first_light, place_detailed_obj};`. Call `first_light(&mut scene);` once before custom light adjustments. Use `place_detailed_obj(&mut scene, "assets/hero.obj", 1.0, position, yaw, 0.57);`. Raw scenes keep their own authored lighting unless they call this helper.
- Give raw scenes a literal `MOVIE_FRAMES` constant. Mark cuts with `// @shot-start 2.5` in seconds and extra action poses with `// @proof 74` in absolute frames. JSON compilation marks the cuts automatically. Declare computed asset paths with `// @asset assets/hero.obj` so a changed file invalidates the cache.
- Proof sheets use quarter dimensions and two samples. Each shot gets up to five evenly distributed frames plus marked action poses. Review warnings about static shots, surface overrides and missing UVs. Fades and intentional holds can trigger warnings. Check full-size stills for defects that disappear in thumbnails.
- First Light caches lossless PNG frames in the output directory's `.first-light/<signature>`. The signature covers the binary, scene, settings and detected asset dependencies. Rerun the same command to resume. Budget disk space for all frames. Use a new output directory after changing undeclared dynamic assets. Final audio is padded or trimmed to picture duration with a warning for mismatches over one frame.
- Final renders are staged until technical QA passes. Missing referenced assets, malformed ARX data, undefined materials and decoding failures are errors. A technical pass does not certify artistic quality. Always inspect the shot sheet and final encode.

## Handing a shot to another agent

Describe what the viewer should notice and how to verify it. For the lake shot, Ketu's tongue clears the flag on the left, the base of the neck remains in the water as the head turns, and the flame stays identifiable in the wide view. Evaluate those details in the rendered poses. A high edge count alone could come from noise or a mountain behind an out-of-focus face.

For each shot, record the subject's action, the object or surface it touches, the camera move, one lighting cue, and the most likely visual defect. Assign each agent a specific file or asset. Give neighboring agents the same world units, origin, facing axis and attachment locations. A worker should name the files changed and tests run. The integrating agent owns the final review.

### Pick the critical poses

In a JSON shot, `proof_times` is an optional array of seconds from the start of that shot. `hero_time` selects a full-resolution inspection frame, also in local seconds. Times must be within the shot, before its end. For example, in a five-second shot use these fields alongside the camera and assets.

```json
{
  "duration": 5,
  "proof_times": [2.55, 2.9, 3.25, 3.7],
  "hero_time": 3.083333
}
```

In raw Rattle, mark actions with `// @proof 70` and key close-ups with `// @hero 74` using absolute frame numbers. Both CLIs also accept repeatable `--hero-frame N` with `--lookdev`. Run the benchmark as follows.

```bash
rattle_ai/build_and_render.sh monsoon/first_light.rt renders/acting.jpg --lookdev --hero-frame 74
```

Open `renders/acting.jpg` for the camera move, `renders/acting.hero-000074.png` for the clean full-size surface check, and `renders/acting.review.json` for asset, exposure and motion review. The hero PNG uses at least eight samples at the requested native dimensions. Look development exports it separately. Final rendering includes marked frames in the contact sheet without paying for duplicate high-sample stills.

### What to do when a proof looks wrong

| What you see | Check first | Correct at the source |
| --- | --- | --- |
| Wax-like skin or one color across the model | Material count, UV assignments, overrides and texture paths | Restore distinct MTL assignments. Tune roughness and bump under the shot lighting. |
| Sharp surroundings and a blurry subject | Compare the clean hero frame and the camera target | Follow the subject with the focal target. Reduce aperture if the action leaves the focal plane. |
| Moving scenery and a rigid subject | Compare the center and whole-frame motion metrics with the intended subject position | Animate the joint or deformation that carries the action. Anchor the point of contact. |
| White patches or black silhouettes with missing detail | Inspect the clipping fractions and review the individual poses | Adjust the key, fill, emissive strength or exposure before raising samples. |
| Objects merge or leave the frame | Compare frames immediately before and after contact | Reposition the secondary prop or change the camera path and check again. |

The diagnostics use the center half of each dimension as a proxy for the subject. They measure luminance and motion before captions. They cannot identify a character, judge anatomy or certify realism. A close-up outside that region requires visual inspection.


### Asset checks before rendering

First Light checks the position, UV and normal indices for every OBJ face. A malformed mesh or an undefined material identifies the source path and line. When a UV is missing, inspect the material assignments on those faces. An untextured metal rim may be intentional, while a missing UV on the hero's face needs correction. Verify every surface map listed by the MTL resolves relative to that MTL. Rerun the proof after fixing the source.
