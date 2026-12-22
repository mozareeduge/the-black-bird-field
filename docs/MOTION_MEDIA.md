# Motion and static-fallback contract

## What moves now (Ink)

The only motion is in the ink, drawn as inline SVG and moved by CSS and small scripts:

- **Arrival.** The near strokes come to full density once, about 100–420 ms. It does not replay on Back.
- **Pointer, focus, touch.** Only near strokes respond, by a few pixels. In the field the two groups behind move less and later.
- **Page change.** A short crossfade where the browser supports it.

Letterforms never move. Nothing loops. Scripts read one state, `<html data-motion="on|paused|reduced">`. "Pause motion" is remembered in `localStorage` (`tbbf-motion`). Reduced motion applies from first paint. Nothing moves in a hidden tab. Without JavaScript the drawings are complete.

## Video loops (kept, not shown)

No page plays video. The loop files and the `motion` blocks in the work records remain, and the build still checks them: an enabled block must have its files. Motion exists to show temporal behaviour a still cannot carry; if a loop returns to a page, the contract below applies.

## Delivery contract

- H.264 MP4, no audio, muted, loop, `playsinline`.
- Desktop + mobile files per motion-enabled work.
- Current loop target: approximately 10 seconds.
- Maximum file budget encoded in source validator: 1.5 MB per file.
- Poster is visible before video and remains the semantic fallback.
- A page loads only the video source it shows.
- Reduced Motion / Save Data / no-JS / media failure never removes access or meaning.

## Per-work temporal grammar

| Work | Temporal verb | Authored fallback |
|---|---|---|
| The Black Bird | focus travel → afterglow | `view-midpoint` |
| Winter Road | approach → condense → recede | `view-midpoint` |
| UNHAPPY Scenario | fail → reconnect → report → return | `view-reconnecting` |
| Grave-Machine | tick → accrue → retain trace | `view-midpoint` |
| TAROKO REMIXER | edit → propagate → inspect evidence | `view-midpoint` |
| Power Outage | draw → arrive → go out | `view-outage` |

Still-only works (no motion block): Hamlet Pop-Upper, DeadSearch. Their Home preview and project hero use the still poster.

The current package loops are constructed from authentic v07/v08 captured work states with restrained cross-dissolve and minute optical drift. When a corrected live runtime can be captured directly, authentic runtime capture outranks reconstructed interpolation.

## Reproduction

`python scripts/build_motion_media.py`
