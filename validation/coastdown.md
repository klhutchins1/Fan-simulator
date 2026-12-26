# Coast-down shaft power

Spin the fan up, cut the drive, and log the slow-down. Blade torque follows
`T = I dω/dt`. The fit is `I dω/dt = −(c0 + c1 ω + k ω²)`, and blade power is
about `k ω³`.

Log tach **edge timestamps**. Do not count pulses in 50–100 ms windows.

A second NF-A12x25 was not bought. The genuine impeller can be coasted only
before the donor is stripped. Whether the tach still pulses at 0 % PWM is unknown.
Cut the drive with 0 % PWM and keep 12 V on if a later measurement is made.
This page does not record a hardware run.

Sidecar path, when a design is stored: `validation/measurements/<id>.coastdown.json`.
`--linear-term` keeps the optional `c1 ω` term.
