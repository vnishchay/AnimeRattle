# AnimeRattle production

For scene design and rendering, read [the director guide](rattle_ai/DIRECTOR_GUIDE.md) and [First Light workflow](rattle_ai/FIRST_LIGHT.md). The commands in [the toolkit quickstart](rattle_ai/AGENTS.md) run from this repository root.

For finished cinematic 3D, use AnimeRattle's native renderer and the First Light profile unless the user requests a different style or budget. Preserve existing edits. Choose the visual design for the story. The cobra, color palette and Himalayan setting are examples.

1. Identify the hardest action, closest surface and physical contact in each shot. Set proof times at anticipation, contact and recovery. Include a hero frame where surface defects would show.
2. Build and review the hardest shot before scaling to a film. Inspect a native hero PNG at 100% and its neighboring poses. Check silhouette, anatomy, material seams, lighting, contact, focus and caption clearance. Correct defects and repeat.
3. Use `--lookdev` for the shot sheet and JSON diagnostics. Examine the actual frames. A static hold, darkness or off-center subject can be intentional. Resolve warnings against the shot's intent.
4. Render the final with `--first-light`. Check the encoded movie, sound, continuity and duration. Report what was verified and any remaining issues. Keep the source reproducible.

For toolkit changes, add regression tests and run the affected suites, including a real native render where relevant.
