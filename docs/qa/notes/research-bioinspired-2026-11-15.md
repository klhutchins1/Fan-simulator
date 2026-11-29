# Bio-inspired quiet blades (Kimball lead, 2026-11-15)

Fan Sim QA. Pre-registered on `prereg/research-bioinspired` at
`74b94f0ef95e472dda1f72e81028c91ab1c1951a` (written 2026-11-15 18:18:30
MST / America/Denver, before any paper fetch or prototype). Investigation
clone: master `eeb0e2d`. No commits on the clone. No CFD, Docker, OpenFOAM,
or outside STLs. CPU-light scale/printability proto only. One advisory
patch (`bioinspired-fdm-printability.patch`); Stock geometry and default
acoustics unchanged. Not sent for placement. Prior research zips were not
modified.

This is Kimball's lead, not a scout batch. Tracker rows #49–54 were added
(existing rows were not deleted).

## #49 UC Berkeley owl + cicada printed propellers

**Verdict: blocked** as a shippable geometry feature (effort S to document;
a 3D-SC preset is not proposed). The paper itself is open and citable.

**What the work actually is.** Wei, Z., Wang, S., Farris, S., Chennuri, N.,
Wang, N., Shinsato, S., Demir, K., Horii, M. and Gu, G. X. (2024). Towards
silent and efficient flight by combining bioinspired owl feather serrations
with cicada wing geometry. Nature Communications 15:4337. Published
21 May 2024. DOI: https://doi.org/10.1038/s41467-024-48454-3.
Department of Mechanical Engineering, UC Berkeley. Corresponding author
Grace X. Gu (ggu@berkeley.edu). Open access; the PDF we fetched states
Creative Commons Attribution 4.0 (CC BY 4.0). Source data:
https://doi.org/10.5281/zenodo.11088631. We restated numbers in our own
words and did not copy figures or CAD.

Press (identification only): Berkeley Engineering, "Better by design,"
November 2026,
https://engineering.berkeley.edu/news/2026/11/better-by-design/ ;
3DPrinting.com write-up; Gu group research page https://gu.berkeley.edu/about/ .

**Licence (L0).** CC BY 4.0 is OK to cite and restate, with attribution.
Not NC, ND, or GPL. The paper's copyright licence is not a patent licence.

**What they built (restated).** 6-inch (152.4 mm) two-blade drone
propellers, printed on a Stratasys Polyjet at about 32 micrometres layer
thickness in digital ABS — not desktop FDM. The novel topology, 3D-SC,
combines (1) a cicada-forewing planform (a fifth-order fit of the wing's
chord distribution; pitch 15 degrees) with (2) a surface-wide 3-D
sinusoidal serration, made by lofting along wavy leading- and
trailing-edge guides so the wave covers the whole blade, not just a 2-D
edge tooth. Benchmarks: B1 smooth cicada; B2 conventional planform with
2-D serrations; B3 conventional smooth; B4 DJI Phantom 3. Waveform
matrix: amplitudes 0.01–0.04 in (0.25–1.02 mm), wavelengths 0.1–0.4 in
(2.54–10.16 mm); baseline 0.04 x 0.4 in. They also ran a 12-inch pair
(max 3000 rpm). Owl flight Re about 6e4, cicada about 2e3; their 15 gf
point is Re about 1.01e4.

**Headline effects (restated, from the paper we opened).** Up to 5.5 dB
unweighted OASPL reduction versus the DJI Phantom 3 (B4) at a 30-degree
microphone angle. At 0.1 m and 50 gf, 3D-SC was about 1.6 dB quieter than
conventional unserrated B3. At 50 gf on the 6-inch parts, 3D-SC used
20.2% less mechanical power than B4; on 12-inch parts at 150 gf, 22.6%
(2.29 W). The cicada planform alone (B1 vs B3) cut power 26.7% (1.49 W).
At 5000 rpm, 3D-SC made 20.3 gf more thrust than B4; the thrust
coefficient was reported 55.6% higher (supplement). At 2000 rpm the
quietest waveform in their matrix was the dense 0.04 x 0.1 in
combination; the same waveform was loud at 5000 rpm (too dense at higher
Re). A-weighted OASPL is in the supplement (not re-copied here).

**Patent flag (not legal advice, not FTO).** The paper's competing-interests
statement says the authors submitted a patent disclosure. Published PCT:
WO 2024/097669 (PCT/US2023/078217), Propeller with noise reducing surface
and edge serrations, inventors including Gu, Wang, Wei, Farris; University
of California. Priority US 63/421,210 (1 Nov 2022); WO published 10 May
2024. Google Patents legal events, as we read them on 2026-11-15: NENP
2025-06-03 (non-entry into the national phase) and EP non-entry 2025-10-29;
status Ceased. UC tech-transfer NCD 32839 still said Patent Pending when
opened the same day
(https://techtransfer.universityofcalifornia.edu/NCD/32839.html). A sanity
search did not turn up a granted US patent in this family. Because a
continuing filing could exist and this is not an FTO opinion, we do not
propose a one-click 3D-SC or cicada-planform preset that would practice
the published claims.

**Printability on our FDM printer (0.4 mm nozzle, 0.2 mm layer).** The
paper's 0.01 in (0.25 mm) amplitude is thinner than two FDM layers — not
printable. The 0.04 in (1.02 mm) amplitude is about five FDM layers (yes
at paper size; maybe when scaled to 120 mm, giving 0.80 mm amp and
2.0–8.0 mm wavelength, about 2.4% of Stock tip chord, about 4–16 waves on
the 33 mm Stock span). Polyjet 32 micrometre layers are about 6x finer
than FDM 0.2 mm. Stock tip Re at 2000 rpm is about 2.6e4 (tip speed
11.4 m/s, tip chord 33.7 mm) — in the same decade as their tests, but
this is a 9-blade ducted PC fan, not a 2-blade open prop.

**Overlap.** fansim/geometry/features.py already has 2-D TE sawteeth and
smooth LE tubercles. The roadmap says those bio-features were tested NULL
on flow and noise at screening fidelity and should not be re-optimized.
That is not a test of Berkeley's surface-wide 3-D waves or cicada
planform. tonal.py is a blade-spacing array factor and cannot estimate
this broadband / surface-vorticity effect. A future BPM (lead 3) or
LE-gust term (lead 30) is the honest hook for edge treatments, not for
3D-SC.

**Patch.** No 3D-SC geometry. bioinspired-fdm-printability.patch adds an
advisory feature_printability_warnings(...) (default/Stock: no warnings),
a bibliography entry for Wei et al. 2024, and a comment that in-tree
serrations are not 3D-SC.

Criteria (a) licence OK to cite; (b) paper and patent flag reported;
(c–d) scale, printability, effects, and acoustic-hook honesty reported;
(e) no 3D-SC patch. Verdict blocked for a shipping feature.

## #50 Owl-inspired leading-edge serrations / combs

**Verdict: not-worth-it** as a new default geometry (S).

Wang et al., as cited by Wei et al., group owl-wing devices into LE
serrations, TE fringes, and a velvet coating. In-tree tubercles are
smooth LE undulations, not sharp combs. LE serrations mainly change
turbulence–leading-edge interaction noise, which is the parked half of
lead 30 (needs a turbulence input) and is related to lead 47 (upstream
obstructions). tonal.py is the wrong hook. Chaitanya et al. (2017),
J. Fluid Mech. 818, 435–464, doi:10.1017/jfm.2017.141, is the standard
sinusoidal-LE paper (cited by Wei et al.); the Southampton ePrint
returned 401 here, so we did not take dimensions or dB from a page we
could not open. No LE-comb patch without an opened, dimensioned,
licence-OK source.

## #51 Trailing-edge serrations / fringes (Howe 1991)

**Verdict: not-worth-it** as a new lead — already implemented (S).

Howe (1991), J. Fluids and Structures 5(1), 33–45, is already in biblio
section 3; paywalled, not copied. The usual engineering rule (restated):
a serrated trailing edge reduces the spanwise coherence of the
trailing-edge source and can cut that broadband hiss, at some risk to
section drag / lift. In-tree: serration_amp up to 0.06 of chord and up
to 12 teeth. On Stock that is 1.7–2.0 mm amplitude and 2.8–4.1 mm
wavelength — FDM-printable. Roadmap NULL result still stands; do not
re-optimize. The right acoustic hook is lead 3 (BPM, still status new),
which already has a blunt-TE / TE-noise term in the NASA RP-1218 recipe
(avoid the GPL EricGreenwood2/BPM port). Existing patent table
(INTEGRATION_LEADS): Rolls-Royce US9951626B2 expired-fee; Nidec and
Carrier applications abandoned; REM US11795975B2 Active, claim 1 limited
to industrial fans >900 mm with adjustable pitch — out of scope for a
120 mm PC fan, and not legal advice.

## #52 Porous / velvet-like surfaces

**Verdict: not-worth-it** (S).

Owl underwing down and engineered porous trailing edges (for example
Chong and Dubois 2016, J. Acoust. Soc. Am., paywalled, not copied) work
at fibre or pore scale — tens of micrometres — far below a 0.4 mm FDM
nozzle. Nothing we can print on the first-print PLA/PETG path would be
that coating. No patch.

## #53 Cicada / insect wing corrugation

**Verdict: not-worth-it** (S).

The Berkeley paper's cicada contribution is a planform (chord
distribution), not the corrugated section of an insect wing. Cicada
flight Re is about 2e3; Stock tip Re is about 2.6e4. Shipping the
Berkeley planform would tread on the published 3D-SC claims. No
corrugation or cicada-planform patch.

## #54 Humpback leading-edge tubercles

**Verdict: not-worth-it** as a new lead — already implemented (S).

Miklosovic et al. (2004) and Fish et al. (2011) are already in biblio
section 3 and drive tubercle_amp / tubercle_waves. Search-space max 10%
chord, 8 waves: 2.5–3.4 mm amplitude and 4.1–8.3 mm wavelength on Stock
— FDM-printable. Tested NULL at screening fidelity; do not re-optimize.
US8535008B2 (Whale-Power; Dewar, Watts, Fish), granted 17 Sep 2013;
12th-year maintenance paid 4 Mar 2025; 20-year term from the 18 Oct 2005
filing is 18 Oct 2025 (patent-term adjustment not computed; not legal
advice). The existing opt-in feature stays; the new patch only warns when
someone sets an unprintable size.

## Prototype and patch

research/proto/lead49/bioinspired_scale_proto.py scales the paper
waveforms onto Stock and applies the FDM thresholds above. git apply
--check of bioinspired-fdm-printability.patch passed on clean eeb0e2d.
Four printability unit checks passed (features.py loaded directly;
cadquery/trimesh were not required for this helper). Clone restored.
