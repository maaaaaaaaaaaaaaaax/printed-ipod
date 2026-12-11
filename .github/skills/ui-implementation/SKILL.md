---
name: ui-implementation
description: Use when implementing UI components or screens (the ui layer, Figma replication, rendering to the 480x384 print image) in this repository.
---
 
# UI implementation
 
## Source of truth
 
- The Figma UI file is the spec: https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1
- Read it with the Figma tools: `get_metadata` for structure, sizes and positions, `get_screenshot` for the visual target. Use `get_design_context` only for measurements and text; its generated code is web code and must not be ported.
- Work from the frame or component named in the phase. Do not invent layout the designs do not show.
- Component names in code mirror Figma: `iPod / Menu row` becomes `menu_row`, `iPod / Scrollbar` becomes `scrollbar`, and so on. Variants (`Default`, `Selected`, scrollbar `Position`) become arguments.
 
## Rendering rules
 
- Draw on a 1-bit canvas of 160x128 logical pixels. Upscale 3x with nearest neighbour to 480x384 as the last step, once, in one place.
- Use the bundled ChiKareGo2 font with antialiasing off (`draw.fontmode = "1"`). Never draw text after upscaling.
- All sizes, offsets and the font size live as named constants in `ui/theme.py`. No magic numbers in components or screens.
- Components are pure functions: arguments in, drawing on a given canvas or a new image out. No state, no I/O, no clock, no imports from `player`, `input`, `app` or `printkit`.
- Screens compose components and take already-prepared view data (visible rows, selected index, track, position). They do not scan the library or touch the reducer.
- One `list` screen implementation serves every list; do not copy it per menu.
- Long text is truncated to the row width in one shared helper, not per component.
 
## Verifying
 
- Every component and screen has a snapshot test: render a fixed input and compare pixels exactly against a stored PNG under `tests/ui/snapshots/`.
- Create each snapshot by rendering, then viewing the PNG next to the Figma screenshot. Fix differences in the code, not in the snapshot. Update a snapshot only for an intended design change.
- Cover the edge cases the designs imply: first and last row selected, list shorter than six rows, text wider than a row, unknown or missing tags, track at 0 percent and near the end.
- Screens render without a printer: output goes to a PNG and is never sent to `printkit` in UI phases.
 
## Done when
 
- Every Figma frame in scope can be rendered from a state value and matches its screenshot.
- Snapshot tests pass and `just check` is green.
 
