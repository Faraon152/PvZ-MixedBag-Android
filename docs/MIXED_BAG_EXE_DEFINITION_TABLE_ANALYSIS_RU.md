# Static EXE analysis: Mixed Bag definition tables and PE cross-references

Target: user-supplied patched PlantsVsZombies.exe (SHA-256 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9). Architecture: PE32 / i386. Analysis uses LLVM objdump and direct absolute pointer cross-references. No PDB was available.

## 1. Definition-table accessors found

The following code locations contain a direct reference to the named global string and a bounds/record-validation pattern. The addresses below are observed code locations, not recovered C++ symbol names.

| Table/string | Code reference | Candidate routine start | Observed index guard | Record stride |
|---|---:|---:|---:|---:|
| gPlantDefs | 0x48209D | 0x482060 | 0 <= index < 0x5C | 0x24 |
| gZombieDefs | 0x52CABC | 0x52CA30 | 0 <= index < 0x2C | 0x24 |
| gModifierDefs | 0x48E8BC | 0x48E830 | 0 <= index < 0x12 | 0x24 |
| gDeckDefs | 0x73ECFC | 0x73EC70 | nearby guard 0 <= index <= 5 | 0x30 |
| gGadgetDefs | 0x73EE5C | 0x73EDD0 | nearby guard 0 <= index <= 8 | 0x18 |
| gPerkDefs | 0x8398AC | 0x839820 | nearby guard 0 <= index <= 0x0E | 0x1C |

The guard and stride pattern is consistent with definition accessors and gives useful candidate table sizes: 92 plant slots, 44 zombie slots, 18 modifier slots, 6 deck slots, 9 gadget slots, and 15 perk slots. Treat these as static-analysis findings, not verified gameplay availability: an enum slot may be reserved, hidden, or unavailable in a given mode.

## 2. Quick Play and modifier references

- The string Quick Play is referenced at 0x4657B8 and 0x47591F.
- MODIFIER_PORTALS is referenced at 0x426AEC/0x426AF2 within a routine beginning at 0x426A90. That routine writes integer/float values and a pointer to the modifier name into a global data block, consistent with initialization/registration data. It does not reveal the runtime portal algorithm.
- gModifierDefs has a direct reference at 0x48E8BC.

These are repeatable navigation anchors for deeper disassembly and source mapping. They do not prove that the matching Android systems are implemented.

## 3. New repository tooling

Added tools/audit_mixedbag_pe_xrefs.py, a dependency-free PE32/i386 parser that reports direct absolute references to selected strings in .rdata. Added unit tests in tools/test_mixedbag_pe_xrefs.py and wired them into the M3.2 validation workflow.

The tool deliberately reports limitations: indirect references, hashed names, and table-driven lookups are not resolved, and a reference address is not necessarily a function entry point.

## 4. Implementation consequence

The table-size findings provide concrete constraints for the next porting stage. Before creating Android enums or data arrays, the next analysis must recover:
1. the full enum order and names for every slot;
2. each definition record's field layout and initialization values;
3. cross-references from these accessors into spawn selection, plant placement, projectile dispatch, zombie update, wave selection, and Quick Play state transitions;
4. which definitions are unlocked/available in each game mode.

Do not fill missing slots with guessed vanilla values. The PDB with GUID 8dec6f3a-3d7e-4026-92e4-0ee990e17e70 and age 743 remains the best next artifact, but static analysis can continue without it.

## 5. Status boundary

This analysis has not implemented the 92 plant slots, 44 zombie slots, 18 modifier slots, decks, gadgets, or perks in the Android engine. It has only identified table-accessor candidates and bounds in the patched Windows EXE. No APK was built and no protected checkpoint was modified.