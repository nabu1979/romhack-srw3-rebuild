# Media encoding basis

Read on 2026-10-12. Only public specifications/source were viewed. No third-party
code was downloaded into this package, installed, compiled, or executed.

- [ECMA-130, second edition (June 1996)](https://ecma-international.org/wp-content/uploads/ECMA-130_2nd_edition_june_1996.pdf), section 14.3 and normative Annex A, printed pages 16 and 25–29. The CRC polynomial is the product of two degree-16 polynomials; its reflected representation is `0xD8018001`. RSPC uses GF(256) with polynomial `0x11D`, two parity-check equations, P columns, and wrapped Q diagonals. This patcher solves those equations directly with Horner evaluation and division by 3. Tests independently encode via polynomial long division by `(x+1)(x+2)` and the word/lane matrix. ECMA-130's Mode 1 field positions are not substituted for XA positions.
- [ECMA-168, second edition (December 1994)](https://www.ecma-international.org/wp-content/uploads/ECMA-168_2nd_edition_december_1994.pdf), Annex C.2.1, printed pages 113–114. This supplies the XA Mode 2/Form 1 field geometry: 12-byte sync, 4-byte header, 8-byte subheader, 2048-byte data, 4-byte EDC, 172-byte P, and 104-byte Q.
- [mkpsxiso official `cdwriter.cpp`](https://github.com/Lameguy64/mkpsxiso/blob/master/src/mkpsxiso/cdwriter.cpp), `CalculateForm1`, `SetSubHeader`, and sector-address generation. Read-only confirmation of XA conventions: EDC includes both subheader copies and payload; ECC calculations substitute four zero bytes for the address/mode; Q includes generated P; duplicate subheaders and LBA+150 BCD addressing are preserved. The on-disk address is not zeroed. The parent has not authorized restoring or running mkpsxiso; none was restored or run.
- [mkpsxiso official `edcecc.cpp`](https://github.com/Lameguy64/mkpsxiso/blob/master/src/mkpsxiso/edcecc.cpp), read-only cross-check of the reflected CRC polynomial and Galois field. This package's parity encoder uses an independently written equation solver rather than reproducing that source's lookup/accumulator routine. All algorithms are mathematical operations on supplied bytes.

The standard and official implementation links are sources of specification,
not execution dependencies. No web access is required to run these tests.

Caveat: CHD container verification is not evidence that altered raw sectors have
valid EDC/ECC. This package verifies the raw-sector fields themselves. It makes
no optical-media, physical drive, BIOS compatibility, or game-behavior claim.
