# Pre-registration: lead 76 Campbell strut orders (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 14 (research lead #76).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/14
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

The vibration gate's pass/fail follows strut engine orders 4×, 8×, and 12×, not blade-pass frequency. Advice must not say to use fewer blades. A 12× crossing inside the PWM window is a watch, not a reject. Default Stock PETG stays acceptable (`ok` true) with that watch.

## Pass / fail (committed before the edit)

1. **Default plate.** `flutter_report(BladeParams())` has `bpf_ok`, f1 above 1.2× BPF, and `ok` true. FAIL otherwise.
2. **Stock watch.** Stock-like stations at PETG have f1 399.91 Hz within 0.1 %, margin about 1.333, `ok` and `campbell_ok` true, `campbell_watch` true, one in-window 12× crossing near 1999.5 rpm of severity "watch", and the reason says watch and 12× and does not say "drop blades". FAIL otherwise.
3. **Blade count.** Thinning to 0.75 leaves f1 at 299.93 Hz within 0.1 % for both 9 and 5 blades. 9 blades fail the old BPF margin and 5 blades pass it, but both stay `ok` with the same 12× watch near 1500 rpm. FAIL if blade count changes the Campbell result.
4. **Half thickness.** Scale 0.5 fails on an 8× strong order near 1500 rpm for both 9 and 5 blades, and the reason does not say "drop blades". FAIL otherwise.
5. **Closed form.** `crossing_rpm(399.91, 12)` equals `60 * 399.91 / 12`. In-window orders at 299.93 Hz are just 12. FAIL otherwise.
6. **Message.** The user message names the frame or a strut and does not say "drop Blades". `max_blades_for_margin(384, 2000)` stays 9. A 30000 rpm TPU case fails Campbell and does not say "drop blades" or "fewer blades". Default TPU has a strong order at or below the window. FAIL otherwise.

INCONCLUSIVE is not a pass. No CFD. This replaces the blade-count rejection advice on purpose.
