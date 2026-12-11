# Validation status

2026-12-11 initial release candidate.

- 0.6 mm: derived from session-used AD5M PLA settings. A recent one-part job was
  transferred and the printer reported BUILDING_FROM_SD/HOMING. This is NOT proof
  that the print finished or that the improved purge eliminated nozzle contamination.
- 0.25 / 0.4 mm: conservative derived profiles, not physically printed or calibrated
  as part of this release. Start with the generated coupon and tune for the actual PLA.
- Generalized process uses three walls / 30% infill. It does not include object-specific
  100% infill or narrow-wall overrides from private engineering parts.
- Geometry, settings, audit regression tests and GUI validation are recorded separately
  in SOFTWARE_CHECKS.md. They must not be described as physical validation.
- Bed adhesion, snap-fit retention, fatigue, thermal creep, firmware preamble and
  unknown actual nozzle diameter are outside automated validation.
- The 0.25 mm first layer is 0.14 mm, within the installed vendor max layer limit;
  this is not a universal small-nozzle PLA calibration.

Record future tests with nozzle, firmware, slicer version, PLA, plate, profile commit,
orientation, observed first layer, completion result and measured dimensions. Do not
put private device identifiers or network addresses in public reports.
