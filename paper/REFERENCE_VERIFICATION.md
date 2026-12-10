# Reference Verification

Checked 2026-12-09 against Crossref DOI records, OpenAlex, and publisher pages.
Only works with a resolvable bibliographic record are marked VERIFIED.

## `RESEARCH_PAPER.md` (narrative references)

| # | Citation | Status | Evidence |
|---|---|---|---|
| 1 | Cameron & Miller (2015), *Journal of Human Resources* 50(2), 317-372 | VERIFIED | DOI 10.3368/jhr.50.2.317 |
| 2 | Humble & Farley (2010), *Continuous Delivery*, Addison-Wesley | VERIFIED | Book record, ISBN 978-0321601919 |
| 3 | Kumara et al. (2021), *Information and Software Technology* 137, 106593 | VERIFIED | DOI 10.1016/j.infsof.2021.106593 |
| 4 | Landis & Koch (1977), *Biometrics* 33(1), 159-174 | VERIFIED | DOI 10.2307/2529310 |
| 5 | Zerouali, Opdebeeck & De Roover (2023), MSR, 523-533 | VERIFIED | DOI 10.1109/MSR59073.2023.00078 |
| 6 | Rabkin & Katz (2011), ASE, 193-202 | VERIFIED | DOI 10.1109/ASE.2011.6100053 |
| 7 | Xu et al. (2015), ESEC/FSE, 307-319 | VERIFIED | DOI 10.1145/2786805.2786852 |

Four entries in the previous version of `RESEARCH_PAPER.md` had no matching
record: "The anatomy of infrastructure-as-code smells", "An empirical study of
security smells in Helm charts", "How do programs become misconfigured?", and
"Systems execution leak". They were replaced with the verified works above that
support the same sentences. No claim in the text now depends on an unlocatable
reference.

## `paper/references.bib` (LaTeX manuscript)

| Key | Record | Status | DOI |
|---|---|---|---|
| rahman2019systematic | Rahman et al. (2019), IST 108, 65-77 | VERIFIED | 10.1016/j.infsof.2018.12.004 |
| rahman2019seven | Rahman et al. (2019), ICSE, 164-175 | VERIFIED | 10.1109/ICSE.2019.00033 |
| rahman2023security | Rahman et al. (2023), TOSEM 32(4), 99 | VERIFIED | 10.1145/3579639 |
| zhang2026configuration | Zhang et al. (2026), TSE 52, 1125-1144 | VERIFIED | 10.1109/TSE.2026.3659785 |
| xu2015knobs | Xu et al. (2015), ESEC/FSE, 307-319 | VERIFIED | 10.1145/2786805.2786852 |
| yin2011empirical | Yin et al. (2011), SOSP, 159-172 | VERIFIED | 10.1145/2043556.2043572 |
| cohen1960coefficient | Cohen (1960), EPM 20(1), 37-46 | VERIFIED | 10.1177/001316446002000104 |
| kaplan1958nonparametric | Kaplan & Meier (1958), JASA 53(282), 457-481 | VERIFIED | 10.1080/01621459.1958.10501452 |

All eight `.bib` keys resolve at their stated venue, volume, and pages.
