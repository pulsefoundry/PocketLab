# PocketLab Main R1 — bare PCB fabrication

Revision R1, 2026-12-09. Main board only. Quantity is chosen by the owner; no order has been placed.

- Finished outline: **80.00 × 100.00 mm**, following the **centreline** of the closed Edge_Cuts profile. The 0.05 mm plotting stroke can make viewer bounds appear as 80.05 × 100.05 mm; do not use the outside of that stroke as the route path.
- FR-4, four copper layers, nominal finished thickness **1.6 mm**. ENIG finish. Outer copper nominal 35 µm; inner copper nominal 18 µm.
- Stack from component side: **F_Cu.gtl / In1_Cu.g1 / In2_Cu.g2 / B_Cu.gbl**. L2 is the continuous GND reference. L3 carries auxiliary signals/power plus GND fill. Do not reorder layers.
- Suggested outer-to-inner dielectric spacing about 0.20 mm each side; nominal core 1.074 mm in CAD. Manufacturer may use a standard equivalent 1.6 mm four-layer stack. No controlled-impedance acceptance requirement is specified; USB is intended for Full Speed qualification in this revision.
- Minimum drawn trace width 0.15 mm; net clearance 0.20 mm. All vias are plated through, **0.60 mm pad / 0.30 mm finished drill**; no blind/buried/microvias. Via tenting is defined by mask Gerbers. Preserve the exposed MCU pad opening.
- Excellon files are millimetres, absolute coordinates, shared fabrication origin at the **lower-left board corner**; X right, Y up. PTH: 363 features including 4 plated slots. NPTH: 6 round holes (four Ø2.7 mm mounting holes and two Ø0.65 mm connector locating holes).
- The four USB shell slots are plated; they must not be converted to NPTH. Module header finished drill is 1.10 mm.
- Top assembly only. Bottom paste file is intentionally empty. The top stencil contains nine 1.5 × 1.5 mm windows for the MCU's 6 × 6 mm exposed GND pad, 56.25% nominal coverage. Preserve these windows; do not replace with one solid 6 × 6 opening. Thermal vias are outside the paste windows and covered on the back; plugged/filled vias may be discussed for assembly yield.
- Gerbers use X2 attributes with aperture macros disabled. Mask files describe openings. Silkscreen has been clipped against mask openings.
- Manufacturing files are outputs from the same reviewed KiCad PCB. Electrical checks, pin audit, independent Gerber/drill readback and simulation reports are provided in the full project package. This is a prototype release and has not undergone physical bring-up.
