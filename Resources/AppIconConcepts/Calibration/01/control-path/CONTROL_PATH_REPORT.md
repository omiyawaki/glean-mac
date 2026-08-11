# Stage 0 Control Path Report

Updated: 2026-08-11T06:35:00Z

## Blender

Status: **blocked before pass**

The first visible Blender control-path save produced
`control-path/roundtrip.blend`. The file was saved through Blender's file
browser first as `Calibration/01/Untitled.blend`, then moved to the required
artifact path without changing the `.blend` contents.

Visible GUI evidence is untracked under:

```text
.build/app-icon-calibration/01/control-path/gui-captures/
```

Key captures:

- `blender-positive-scope-after-correction.png`
- `blender-after-mic-click2.png`
- `blender-after-sim-alert-click.png`
- `blender-reopen-attempt.png`

CLI inspection of the saved `.blend` is permitted by the calibration plan and
reported these objects:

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

Blocking condition:

After quitting Blender and reopening
`Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.blend`, the
host again presented unrelated Simulator/microphone/system-overlay state. The
Blender process was visible/running, but it had no named accessible window for
the reopened file and Computer Use could not positively scope a safe Blender
file window for the required second visible edit.

Per the correction dispatch, this lane stopped here rather than interacting
with Simulator, CoreServicesUIAgent, TCC databases, microphone permission
records, global coordinate clicks, or any other task's UI.

Recommended recovery:

Resume Stage 0 in an isolated local desktop session or alternate safe authoring
host with no active Simulator/iPhone mirroring/control overlays, then reopen
`control-path/roundtrip.blend` through Blender, perform the second visible edit,
save, and rerun CLI inspection/render evidence. Do not bypass the visible-GUI
requirement with scripted geometry.

## Inkscape

Status: **not started**

Blocked until the Blender control path can safely complete or the parent
selects a safe recovery session.

## Icon Composer

Status: **not started**

Blocked until the Blender and Inkscape control paths can safely complete. If
the home-host Icon Composer GUI presents a first-launch agreement prompt, stop
with `NEEDS_USER`.
