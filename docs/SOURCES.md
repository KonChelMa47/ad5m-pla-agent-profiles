# Sources and provenance

Original override values and scripts were assembled from an AD5M PLA workflow.
Vendor presets are resolved from the user's installed software and are not bundled.
No private engineering model or third-party STL is redistributed; the coupon is a box
generated locally by scripts/example.py.

- Flashforge's Orca fork and vendor profiles:
  https://github.com/FlashForge/Orca-Flashforge/tree/main/resources/profiles/Flashforge
- OrcaSlicer preset inheritance:
  https://github.com/OrcaSlicer/OrcaSlicer/wiki/how_to_create_profiles
- Orca import/export:
  https://github.com/OrcaSlicer/OrcaSlicer/wiki/import_export
- Klipper G-code command reference (temperature waits, positioning, extrusion mode):
  https://www.klipper3d.org/G-Codes.html

The installed AD5M base profiles use Klipper flavor, M83 and centered +/-110 mm XY.
The high-park startup is an original override, not a vendor guarantee. In particular,
stock printer preparation precedes the file; this repository does not redefine it.
