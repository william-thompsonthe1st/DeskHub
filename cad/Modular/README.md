# DeskHub modular display mount

Open [the STEP assembly](DeskHub%20Modular%20Display.step) for the assembled position or [drawing A10](DeskHub%20Modular%20Display.dwg) for dimensions, item balloons and the grouped bill of materials. Dimensions are in millimetres. The original Inventor parts remain in the parent directory.

## Adjusting the display

Two copies of the truss arm fit together at a half-lap elbow. Reverse the upper link end for end so the narrow tongues meet on opposite sides of the middle disc. The wide ends fit between the forks on the base and case. The three pivot axes are parallel. The base and elbow set height and fore-aft reach. The top pivot sets screen tilt. Support the case, loosen the relevant knob, reposition and retighten while holding the slotted bolt head if needed.

Each link has 50.80 mm between pivot centres, a 12.065 mm full width and 10.16 mm bores. The sleeves have 10.00 mm outside diameter and 6.20 mm inside diameter. Each is 0.30 mm shorter than its nominal stack to allow clamping. Bolts and hand nuts represent nominal M6 hardware with simplified, unthreaded surfaces.

| A10 | Part from [Parts](Parts) | Qty | Position |
| --- | --- | ---: | --- |
| 1 | DeskHub Base | 1 | Stationary tray |
| 2 | DeskHub Display Case | 1 | Upper fork |
| 3 | Modular Truss Link | 2 | One on either side of the elbow |
| 4 | End Friction Shim | 4 | 0.3175 thick, one per fork cheek |
| 4 | Elbow Friction Disc | 1 | 0.60 thick, between tongues |
| 5 | End Pivot Bolt | 2 | Base and case |
| 5 | Elbow Pivot Bolt | 1 | Elbow |
| 6 | End Shoulder Sleeve | 2 | 31.45 long |
| 6 | Elbow Shoulder Sleeve | 1 | 11.765 long |
| 7 | M6 Thumb Nut | 3 | One per pivot |

## Trying positions in CAD

The STEP file stores a fixed pose. For a movable preview, keep [Adjust DeskHub.FCMacro](Adjust%20DeskHub.FCMacro) beside the Parts folder. In FreeCAD, run the macro from this directory and adjust the three angles. It creates a new document. Select **Keep position** and save a copy to retain the pose. Run the macro again to start a new pose. Individual STEP files share assembly reference frames, so their origins can be offset from the solids.

| Lower link back | Upper link forward | Screen tilt up |
| ---: | ---: | ---: |
| 25° | 30° | 10° |
| 15° | 15° | 5° |
| 40° | 40° | 15° |
| 40° | 12° | 15° |
| 12° | 40° | 0° |

The first row matches the drawing. These five positions were checked for rigid solid interference. The controls do not enforce clearance throughout the motion. The macro placement calculations were checked separately from the FreeCAD interface.

## Before fabrication

The base, case and arm are STEP reconstructions using the original Inventor dimensions and styling. Some internal cuts, edge treatments and truss details are simplified. Check the display, board, cable path, mounting holes and fastener engagement against the actual hardware. Confirm clamp friction, joint strength and stability with the intended display mass before use. Electronics and wiring are excluded.
