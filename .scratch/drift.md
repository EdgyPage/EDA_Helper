# Drift

Open items found by the drift reviewer on `dev`, one line each, naming the commit it reviewed.
An item closes when a later commit fixes it (`[x]` plus that commit), or when a commit's
`No-drift: <item> - <why>` line is accepted by the reviewer. The export to `main` refuses while
any item is open.

    - [ ] D3 | 1a2b3c4 | glossary | what drifted, and the line to change
    - [x] D2 | 1a2b3c4 | version | what drifted - closed by 9f8e7d6

## Items

- [x] D1 | 256ecb0 | standing-docs | CLAUDE.md, under Maintainer agents, says of the Copilot proxy "The evaluation that spawns it is still in the map's fog."; the evaluation is built (`tools/copilot_eval.py`, `docs/copilot-eval.md`, ticket 49) and the export calls its check (ticket 55). Change that sentence to point at `docs/copilot-eval.md`. - closed by 90bbfa7

## Reviewed commits

<!-- one line per review: `- <commit>: <items opened>` or `- <commit>: clean` -->
- e08f405: clean
- e09df42: clean
- 3ffe30c: clean
- 1f19ad9: clean
- 316ef39: clean
- c2cea1a: clean
- 1678089: clean
- 50a9afb: clean
- 46463d1: clean
- 9ff2730: clean
- f8565b4: clean
- 2e98056: clean
- 7d8d2a0: clean
- a6c2b3b: clean
- 643b031: clean
- 0c1291e: clean
- ed78519: clean
- 50f9911: clean
- d9eee6e: clean
- 7cc71ff: clean
- 53465a0: clean
- 779645f: clean
- 92d4fc6: clean
- 841135e: clean
- 17c0aa3: clean
- 734be85: clean
- 0050f31: clean
- 012886b: clean
- 46974bd: clean
- 1be88e1: clean
- e409b97: clean
- c35debc: clean
- 8eca541: clean
- 25bcbe3: clean
- 9d81999: clean
- 6f4c0f9: clean
- d04e39b: clean
- 15e3470: clean
- f821891: clean
- e2a9c14: clean
- f815474: clean
- 5bd9b16: clean
- 7546b2a: clean
- e02a032: clean
- ab4a483: clean
- fbb452d: clean
- a3f5d1c: clean
- e9eeb3a: clean
- 2f41692: clean
- 5c2dffb: clean
- 350e87a: clean
- b0f0d4e: clean
- 256ecb0: D1
- 0a41073: clean
- 5e55cd1: clean
- 21ddca9: clean
- 44ae161: clean
- faf72a2: clean
- 7adb541: clean
- 32c44b8: clean
- aa3640b: clean
- 6b1f807: clean
- e4daf69: clean
- 4437d29: clean
- c0b72ee: clean
- 60983c2: clean
- 2840a49: clean
- 5435c9f: clean
- b95e265: clean
- dee7113: clean
- 2e90eb2: clean
- 15b8364: clean
- 7a15746: clean
- d9ac9fa: clean
- ee39b81: clean
- f2125dc: clean
- 9c943b2: clean
- 2cb14ca: clean
- b843bc6: clean
- 0a3d933: clean
- d97f78a: clean
- abace68: clean
- b400612: clean
- 54578f2: clean
- 0bb8723: clean
- c227831: clean
- 1e35546: clean
- 90bbfa7: clean
- cd4a3a7: clean
- d8da024: clean
- 4052b55: clean
- 56cca06: clean
- de14058: clean
- 0d5f3dc: clean
- 323e8f5: clean
- fa9ad31: clean
- aa62550: clean
- 483a619: clean
- cb8c7fa: clean
- 3d1580b: clean
- d3cb050: clean
- 786911f: clean
- 7d00efd: clean
- 8446ad3: clean
