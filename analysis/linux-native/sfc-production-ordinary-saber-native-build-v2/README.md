# Scenario-1 ordinary saber v2: native build result

The v2 source builds successfully: 17 compiled TUs, 455 existing object reuses,
472 linked objects, 51 authenticated dependency headers. Final symbols require
all v2 owner/reader/receipt/Host namespaces and reject the legacy versions.
Main, restore, generated C and existing functional callback positions are
unchanged. Every protected input matched before and after build.

Binary SHA-256:
96dcb054f08024e067f680b64b4e926f572ae9b6bc55bf5c3cf9cb6d1c2e7268

## Corrected build command

The frozen runtime-v2 README example used a new `-v2` output basename, but the
recipe still restricts temporary output names to its older `-v1` prefix. The
first command rejected this mismatch before any compilation or output creation.
The source recipe was preserved and successfully run with a new, unused path
inside its existing allowed prefix:

```
python3 -B public/sfc-production-ordinary-saber-runtime-v2/build_o2.py --output /tmp/sfc-production-ordinary-saber-native-o2-v1-scenario1-v2
```

The suffix makes this directory distinct from the v1 build; the source,
validation schema and required runtime mode are v2. Use
`SRW_SFC_RUNTIME_MODE=ordinary_saber_counter_once_v2` and the other documented
ordinary-card production test options. A future recipe revision should define
and test the new output prefix consistently rather than copying this naming
mismatch forward.

All 55 newly produced files were additionally archived in a separate private
preservation directory. Full decompression and per-file SHA-256 readback match;
the original temporary build remains available. The 455 reused base objects
remain in their existing preserved locations, not duplicated in this archive.

This is a build result, not a successful native battle or product readiness
claim. The source correction authorizes only the finite scenario-1, actual
manual-choice, no-dialogue event route already described by the v2 receipt.
No game was launched by this build, and no user save, seed or original input
was modified. No new license grant; existing dependency notices remain intact.
