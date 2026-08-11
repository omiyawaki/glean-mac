# Stage 0 Control Path Report

Updated: 2026-08-11T13:12:00Z

## Supersession

Calibration 01 is superseded by Calibration 02 under dispatch
`td1:04dc9deb874a16c0cbfe9b5760e91bd1dcdd870088388c0ead1f6425f0867b68`.
The user stopped the foreground GUI lane because it conflicted with OSRS work's
ownership of the visible desktop. No additional foreground Blender, Inkscape,
or Icon Composer action is authorized in this calibration.

The latest saved `roundtrip.svg` page-size correction is preserved as historical
control-path evidence. It is a square document with equal root dimensions and
viewBox (`270.93332mm`, equivalent to 1024 px at Inkscape's 96 px/in unit
conversion), while retaining the `Paper` and `Cover` layers and editable
`path1`. The black cubic path is only the `CP01` control-path probe used to
prove vector creation, node editing, save, reopen, and export behavior. It is
not Glean icon artwork, not a candidate contour, and not approved visual
direction.

## Blender

Status: **passed**

The first visible Blender control-path save produced
`control-path/roundtrip.blend`. The file was saved through Blender's file
browser first as `Calibration/01/Untitled.blend`, then moved to the required
artifact path without changing the `.blend` contents.

The recovery successor turn resumed after the user explicitly denied the
confirmed Blender microphone prompt and supplied a fresh Jump Desktop screenshot
showing the prompt and stacked Blender-not-responding dialogs were gone. A fresh
Blender instance was launched directly on `control-path/roundtrip.blend`, and
Computer Use positively scoped the visible window as:

```text
roundtrip.blend - Blender 5.2.0 LTS
file:///Users/miyawaki/tools/glean-mac/Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.blend
```

The required second visible GUI edit moved the selected `Cover` object on the Z
axis through Blender viewport hotkeys (`g`, `z`, numeric entry, `Return`) and
saved with `Command-S`.

Visible GUI evidence is untracked under:

```text
.build/app-icon-calibration/01/control-path/gui-captures/
```

Key captures:

- `blender-positive-scope-after-correction.png`
- `blender-after-mic-click2.png`
- `blender-after-sim-alert-click.png`
- `blender-reopen-attempt.png`
- `blender-second-visible-edit-saved.png`

The blocked evidence remains intentionally preserved. After the second save,
Blender produced the standard backup `roundtrip.blend1`; the backup was kept
out of tracked source and moved to:

```text
.build/app-icon-calibration/01/control-path/blender-autosaves/roundtrip-after-second-edit.blend1
```

The backup hash is the first-pass `.blend` hash:

```text
4a5f2b25253395473af8de856f50b4f7c4e5808e3b0bf8ea79b1e8ce02bc1b46
```

Tracked `.blend` hashes:

```text
before second edit: 4a5f2b25253395473af8de856f50b4f7c4e5808e3b0bf8ea79b1e8ce02bc1b46
after second edit:  45111c5191364a59b2c4019110a87ddcf103c206a0b08833be496750450480b8
```

CLI inspection of the first-pass saved `.blend` is permitted by the calibration
plan and reported these objects:

```json
{
  "Camera_Icon": {
    "location": [7.3589, -6.9258, 4.9583],
    "scale": [1.0, 1.0, 1.0],
    "type": "CAMERA"
  },
  "Cover": {
    "location": [0.0, 0.0, 0.22],
    "scale": [3.3, 2.2, 0.06],
    "type": "MESH"
  },
  "Light": {
    "location": [4.0762, 1.0055, 5.9039],
    "scale": [1.0, 1.0, 1.0],
    "type": "LIGHT"
  },
  "PaperBlock": {
    "location": [0.0, 0.0, 0.0],
    "scale": [3.0, 2.0, 0.18],
    "type": "MESH"
  }
}
```

CLI inspection after the second visible edit reported semantic-object survival:

```json
{
  "Camera_Icon": {
    "location": [7.3589, -6.9258, 4.9583],
    "scale": [1.0, 1.0, 1.0],
    "type": "CAMERA"
  },
  "Cover": {
    "location": [0.0, 0.0, 0.24],
    "scale": [3.3, 2.2, 0.06],
    "type": "MESH"
  },
  "Light": {
    "location": [4.0762, 1.0055, 5.9039],
    "scale": [1.0, 1.0, 1.0],
    "type": "LIGHT"
  },
  "PaperBlock": {
    "location": [0.0, 0.0, 0.0175],
    "scale": [3.0, 2.0, 0.18],
    "type": "MESH"
  }
}
```

The direct visible edit was a Z-axis transform on the selected scene state.
`PaperBlock` also persisted a small Z offset of `0.0175`; this is recorded as
observed control-path evidence rather than corrected through scripting.

Diagnostic renders were produced from the saved scene under:

```text
.build/app-icon-calibration/01/control-path/blender-renders/
```

Render hashes:

```text
d048057b28fe14a39d89f442ceae82f277017a021434b20f1f7255f94bbb4e6e  blender-neutral-clay.png
3fc2e271dc6dba70fb42603c4b87d84755a3f426845749f3226d5e7415d5f720  blender-object-id.png
2bec07ee13e1fd753ba72fc92f502c2a50743a048a963bcfa6248428f3ccca1d  blender-silhouette.png
b9ae2ad27008e3a11ce2d0afaa6d680e641fe591b3914779f0d4592268bb3f60  blender-wireframe.png
```

Historical blocking condition preserved:

Before the user-cleared recovery, reopening
`Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.blend`
presented unrelated Simulator/microphone/system-overlay state. Per the
correction dispatch, this lane stopped rather than interacting with Simulator,
CoreServicesUIAgent, TCC databases, microphone permission records, global
coordinate clicks, or any other task's UI.

## Inkscape

Status: **actionable gap after visible vector round trip**

Inkscape was launched as `/Applications/Inkscape.app` and appeared in the app
registry as running under bundle id `org.inkscape.Inkscape`. However,
app-scoped Computer Use state reads timed out before any positively scoped
Inkscape document window could be identified.

Failure sequence:

```text
open -na /Applications/Inkscape.app
sky.get_app_state({ app: "Inkscape", disableDiff: true })
  -> Computer Use server error -10005: timeoutReached
sky.list_apps()
  -> org.inkscape.Inkscape running
sky.get_app_state({ app: "org.inkscape.Inkscape", disableDiff: true })
  -> Computer Use server error -10005: timeoutReached
sky.get_app_state({ app: "/Applications/Inkscape.app", disableDiff: true })
  -> AppleEvent timeout / errAETimeout
```

The one focused remediation for Inkscape terminated the stalled target process
and relaunched the app:

```text
kill 68357
open -na /Applications/Inkscape.app
```

Post-remediation reads still failed:

```text
sky.get_app_state({ app: "org.inkscape.Inkscape", disableDiff: true })
  -> Computer Use server error -10005: timeoutReached
20-second passive settle, then same scoped read
  -> Computer Use server error -10005: timeoutReached
```

No vector document was authored. This is the second Inkscape control-path
failure after one focused remediation, so Stage 0 stops under the plan rather
than authoring geometry through scripts or through an unidentified window.

Corrected causal diagnosis appended by successor dispatch
`td1:47eae775bee5956714cc1429ee1e7ed3b2654c366dd847c3af8706961851d29c`:

The failure sequence above remains historical evidence, but it is no longer
treated as proof of an Inkscape or hardware incompatibility. Parent evidence
reports that Gatekeeper first-launch approval was pending during the earlier
failure and that `syspolicyd` later logged Inkscape as user-approved. A
read-only post-approval diagnostic found the Inkscape process running at
`/Applications/Inkscape.app/Contents/MacOS/inkscape` and
`sky.get_app_state({ app: "org.inkscape.Inkscape", disableDiff: true })`
succeeded without a path retry. Computer Use positively scoped the app window
`Inkscape 1.4.4 (dcaf3e7, 2026-05-05)` with the Welcome/Quick Setup screen
visible.

The user explicitly chose to continue with Inkscape on this evidence. The next
attempt must launch through LaunchServices, perform the required
create-save-quit-reopen-edit round trip through positively scoped visible GUI
interaction, and use the installed CLI only after GUI authoring for inspection
and pixel exports.

Historical fallback recommendation before the user-approved successor:

Use a different directly controllable vector canvas or an alternate safe
authoring host/session where Inkscape exposes a positively scoped window to
Computer Use. If the same Inkscape build is reused, first verify read-only
`sky.get_app_state` can return a named Inkscape document window before any
calibration art is attempted. The post-approval diagnostic satisfied that
read-only precondition, and the user then authorized the Inkscape continuation.

Successor execution result:

Inkscape was brought forward through LaunchServices and stayed positively
scoped as `org.inkscape.Inkscape`. The Welcome flow was dismissed inside the
Inkscape app, a new document window was created, and the visible Layer menu /
Rename Layer dialogs were used to produce exact `Paper` and `Cover` layer
labels. The default empty `Layer 1` remains present.

The visible canvas work produced an editable cubic Bezier path on layer
`Cover`. The path was selected in the node tool, a Bezier handle was dragged,
the file was saved, Inkscape was quit cleanly, the saved file was reopened
through LaunchServices, and a second visible node/handle-level edit was saved.
The reopened app window was positively scoped as:

```text
roundtrip.svg - Inkscape
```

The first GUI save landed as `roundtrip.svg.svg` because the save panel's
automatic extension handling appended `.svg`. The file was renamed without
changing contents to the required path before the reopen:

```text
Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.svg
```

SVG hashes:

```text
first save: 6cecf041dc172877ddf57069e9f4c5729f6b7dfecd07c76eceb76334bad1449d
final save: 5f1b0bf96080cb61b974561fe1206114f81d6dc9ca9580f99832e714afdef6cc
```

Final SVG inspection:

```text
root width:  210mm
root height: 297mm
viewBox:     0 0 210 297
layers:      Layer 1, Paper, Cover
path:        path1, editable cubic Bezier data on layer Cover
rasters:     none
autotrace:   none
```

Final path data:

```text
M 23.537556,92.10357 C 40.218387,66.159913 7.870793,239.60691 74.887443,172.87267
```

Inkscape CLI query after the second save reported:

```text
svg1,88.9608,338.024,194.078,373.53
layer3,88.9608,338.024,194.078,373.53
path1,88.9608,338.024,194.078,373.53
```

The required PNG export sizes were produced under
`.build/app-icon-calibration/01/control-path/inkscape-exports/`:

```text
1024x1024  daf8e637de1957b2290d7075ce65054b882ee40bb6cfee292e6754d2d9c3a042
128x128    ae894860b43eef5ba22043689e1027d4a2b16f2876ebc2c2cbf992c323de9edf
32x32      a74cef397e5c08373cc5101b4610631f9d31deb1b3530d81b1730985b5aa0888
16x16      3f27a72cdad6f1eff9b24ab1982eac881b9d764b92d830d8e8b5f766e1d81ab7
```

Actionable gap:

The explicit 1024-point-square document-size requirement did not pass. The
Document Properties width and height spinboxes stayed at `210.000` and
`297.000` with `mm` units after both a full-window coordinate attempt and a
foreground-window local-coordinate attempt. Evidence captures:

```text
.build/app-icon-calibration/01/control-path/gui-captures/inkscape-docprops-crop-pre-size.png
.build/app-icon-calibration/01/control-path/gui-captures/inkscape-docprops-local-size-entry-failed.png
```

No scripted geometry or SVG metadata correction was applied to bypass the
visible-GUI requirement. Because the saved root document is still A4, Inkscape
Stage 0 is not passed and this lane stops before Icon Composer.

## Icon Composer

Status: **not started**

Blocked until an approved direct-manipulation vector canvas can complete the
Inkscape-equivalent control path. If the home-host Icon Composer GUI presents a
first-launch agreement prompt in a later recovery, stop with `NEEDS_USER`.
