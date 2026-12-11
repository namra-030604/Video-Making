# Direct the shot before animating it

Use this pass for shots whose timing, performance, or composition carries the video. Start with the existing shot plan. Add direction at the level a second animator could execute from the plan alone.

| Decision | Record in the plan |
|---|---|
| Look and palette | The medium, light, and color roles. Identify the accent that belongs to the payoff. |
| Eye path and space | Where the eye starts, what draws it next, and which area stays clear for the subject, crop, or captions. |
| Payoff and cue | The one change the viewer should remember. Record its frame, plus the spoken word or musical hit when one drives it. Lock the frame after measuring the cue. |
| Performance | The poses or states that show anticipation, release, and settle. On a fast action, specify any stretched or exaggerated smear and the frames it occupies. |
| Cadence | Identify the layers animated on twos (one pose held for two output frames). Camera movement and particles can continue on ones. Use twos or smears where the action benefits from them. |
| Ending and exclusions | Describe the handoff to the next shot or the return to the opening pose for a loop. Record what would obscure the action or weaken the payoff. |

## Work from a short timed preview

1. Block the shot with simple shapes, the intended framing, and rough sound. Play it at delivery speed. Check once with sound for the cue and once muted for the eye path and readable action.
2. Inspect stills just before the release, on the payoff, and after the settle. Convert frame numbers to seconds using the delivery frame rate. For projects with the narrated pipeline, pass those times to `vsp.py preview PROJECT --times 1.8,2,3.266666667`. For a silent or music-led sketch, use the Motion Studio contact sheet or pass the same times to the stills tool. Check composition and safe areas at phone size.
3. For an intended loop, watch the **encoded** last-to-first transition as well as checking the source animation wraps. Check that position, direction, and speed carry through the seam. Review the audio join when present. An exact source match at the loop boundary can still produce a visible hitch in playback.
4. Revise the timing or framing before polishing detail. In a crew workflow, share the same plan and locked cues with anyone responsible for animation, sound, or review.

## Worked example

[Night Bloom shot plan](./shot-plan.example.json) describes a five-second silent loop at 30 fps. The bud compresses, frames 58–59 hold a directional smear, and the flower opens on frame 60. Pollen then carries the eye outward while the flower settles.

For this shot, inspect frames 54, 58, 59, 60, and 98. Render frames 0–149 and compare the final encoded frame with frame 0 in repeated playback. Frame 150 is the start of the next cycle.
