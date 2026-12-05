# Build notes

The archived fit-test and repair models represent design iterations, not a single validated release. The enclosure was printed in PLA using a 0.4 mm nozzle, with a manual filament change for contrasting lettering. The PCB measures 60 × 80 mm. Reported approximate button and OLED heights above the PCB were 8 mm and 17 mm. The measured visible OLED window was reported as 25 × 17 mm; CAD source contains other nominal estimates, so do not treat these as interchangeable verified dimensions.

A button guide broke during cleanup. Two alternative repair designs are retained separately: the supplied B2 bracket variants and the earlier clip design. Test fit before assembly; the installed repair variant was not confirmed.

The final physical pin mapping differs from the archived original firmware. Do not power a replacement ESP32 on this perfboard until its pinout and power connections have been verified. Disconnect any suspected damaged OLED. The final tested serial inputs were B1–B3 only.
