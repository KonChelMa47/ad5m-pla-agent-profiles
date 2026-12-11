; AD5M_AGENT_HIGH_PARK_V1 nozzle=0.6
; Stock AD5M firmware must perform homing/preparation before this file.
M104 S150
M190 S[bed_temperature_initial_layer_single]
G90
M83
G1 Z10 F1200
G1 X-108 Y-108 F6000
M109 S180
G1 E-1.0 F1200
M109 S[nozzle_temperature_initial_layer]
G1 Z0.25 F600
; Restore 1 mm retract while moving, never stationary positive extrusion
G1 X-88 E2.45000 F600
G1 X-28 E4.35000 F1200
G1 Y-107 F1200
G1 X-108 E5.80000 F1200
G1 Y-28 E5.70000 F1200
G1 X-107 F1200
G1 Y-105 E5.60000 F1200
; Dry wipe then leave the purge track
G1 Y-85 F1800
G1 X-105 Y-83 F1800
G1 Z0.65 F600
G92 E0
