# 8bit R2 · KP 502030 and blue TTP223

**Order the five-part prototype first.** This is a digital fit revision. A physical assembly and a shop slicer preview are still needed before ordering the full robot.

[Shop package ZIP](Shop-R2.zip) · [Prototype 3MF](8bit_updated/PRINT-FIRST-R2-5-parts.3mf) · [Assembly and test instructions](8bit_updated/Read%20first.txt)

The ZIP contains only the one-plate prototype and the shop order sheet. Send that ZIP to the shop. Do not send the entire repository as a print order. Print one of each at 100% in millimetres. The shop must choose a printer profile and slice the geometry.

| Back row | Front row |
|---|---|
| Shell, tray, raised frame | Touch cap, 33 × 21 × 5 mm dummy |

![R2 exploded view and cross-section](8bit_updated/Fit-guide.png)

## What changed

- The shell now has continuous display guides through the insertion opening. The tray has more space for the OLED, controller and charger PCB edges.
- The frame has tapered locating fingers, a rear wire notch and a wider battery passage. The shell and frame cleared separate ±0.25 mm horizontal displacement tests along each axis. This is a digital stress test, not a printer tolerance guarantee.
- The cap has a 1.08 mm touch membrane over a raised internal contact surface. The front recess identifies where to touch. The rear component area has 2.4 mm relief. Remove the projecting header and check component positions against the instructions.
- Both arm pivot grooves were relieved. The arms are in the full project only.
- The top is about 14.3 mm taller than stock. Use removable tape across both seams. The top has no latch or usable keychain mount.

## Before paying for the rest

Measure the actual boards and wrapped pack. Check the dummy with the wires routed, connector access, retention, and touch response. Never use pressure to make a cell fit. The sensor position is estimated from the photographed variant. Use the [checklist](8bit_updated/Read%20first.txt) for dimensions, support removal and physical acceptance tests.

[Full R2 project, 25 pieces on three plates](8bit_updated/8bit22-KP502030-BlueTouch.3mf)

For a new complete set print all three plates. If keeping the four usable R2 prototype parts, omit those four and print 21 more. The gauge is not part of the robot. The standalone STLs are alternatives for spares. The original PDF in the full project applies only to unchanged assembly steps.

## Verification

Run `python verify.py` with the packages in [requirements.txt](requirements.txt). The checker reads both archives, compares shared meshes and STLs, checks plate separation, and tests simplified board, pack and sensor envelopes plus sampled insertion positions. These checks exclude connector shells, real solder and leads, printer-specific supports and physical joint strength.

[Rebuild script](build_r2.py) uses the original supplied 8bit22.3mf.zip. On Windows with Segoe UI installed, run `python build_r2.py "path/to/8bit22.3mf.zip"` to generate a separate R2 directory. The shop ZIP is assembled from the verified project separately.

Based on tipflow’s original 8bit22. [Firmware and original project](https://github.com/Thisshonrobert/8-bit-Animated-emojis).
