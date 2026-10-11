# Paired combat input: independent read-only review

Result: pass for the prepared arithmetic contract. No new emulator, original-CPU run, original mutation, installation, external write or publication was performed. All new review artifacts stay in this directory; no font images remain.

## Independent checks

- Direct binary extraction, independent of the imported rule models, reproduces SFC pilot3 at displayed L8: record +0D/+0E/+0F/+10/+11 = 47/77/34/73/86, with eight growth terms each. Raw intuition is 200. The dispatch at CPU $00A6C9 transfers the level byte without subtraction; field consumers $00A6EC..$00A735 use the five groups in reverse record order.
- SFC unit39 is HP1500 / EN100 / limit145 / armor raw12; weapon56 is power raw55 and unsigned accuracy100. Unit and weapon pointers are independently resolved from the fixed source.
- Original attacker preparation $009B18..$009B97 takes +0F-derived attack times10 and min(+0E-derived accuracy, limit)+intuition. Original defender preparation $009BA7..$009C5D caps the +0D and +10 derived fields separately, adds their sum to armor raw times10 for defense, and adds intuition to that sum for evasion. This gives attack340, defense240, accuracy277 and evasion320.
- With the explicitly injected coefficients all100, the prepared core is damage650 / hit57. The original core's range is $009D1E..$009E1A. These are core outputs, not final damage, realized hit/miss or natural-game expectations.
- PS1 pilot181 independently yields selectors [94,100,126,125,139,174,61] from seven growth terms at L8. Weapon2 selects attack selector1 via record +1 bit4, and its hit byte is signed0. The stripped original arithmetic gives damage430 / hit87. Later effective-builder ability bonuses are intentionally omitted, so these are diagnostic only.
- Existing independent bsnes results contain 18 growth and 18 core cases; their expected/actual fields agree. All eight documented source/fixture span hashes match the current original ROM. This is a review of stored independent evidence, not a new execution of this exact650/57 pair.
- Fresh make_pair output equals the saved JSON exactly. The seven original paired-input tests passed; the portable package adds three source/output tests for ten total.

## Source and output protection

Wrong-revision SFC and EXE inputs are rejected. Existing output files, same-directory symlink and hardlink aliases, the original ROM and EXE as output targets, are rejected. New output paths are accepted by the portable generator; the earlier private draft additionally confined output to its own directory. Alias tests used harmless temporary sentinel files only. Original SHA-256 values match before and after:

- SFC: 1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34
- EXE: c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7

The portable package preserves exact revision gates and exclusive-new-file creation. It locates modules relative to the repository and accepts explicit input paths. Re-run this independent review with `python -B review_input.py --rom /path/to/owned.sfc --exe /path/to/owned/boot.exe`; it prints numeric JSON only.

## Labels and unsupported extensions

No demonstrated false ability label was found. Existing sources explicitly distinguish semantic ability names from fully verified UI labels; the portable contract should retain record offsets and consumer roles rather than rely solely on labels. The cited observational source calls +0D 操縦, but this review does not upgrade the label evidence to a complete original UI-consumer validation. Source: https://w.atwiki.jp/kotan2132/pages/13.html (read2026-10-11).

Name-linked IDs are adequate to identify the chosen records, not to prove PS1 pilot181's live variant, roster slot or natural C7 arrival. L8 is an explicit fixture selection, not an observed PS1 live level. Neutral terrain, map, size and morale are injected factors, not an original terrain decoder. Nothing here supports a complete codec, full original state decoder, natural mirror battle, final battle result, post-core effects, RNG behavior, resource consumption or reward application.

## Files

- review_input.py: reproducible read-only checks; uses only Python standard library
- review-result.json: independent numeric, source-gate, alias and stored-bsnes audit
- Paired-input test totals and the post-publication-layout recheck are recorded in the parent validation summary.
