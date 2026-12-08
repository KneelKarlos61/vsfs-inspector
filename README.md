# VSFS File System Consistency Inspector

A read-only C command-line utility that examines a 64 KiB Very Simple File System (VSFS) disk image and reports metadata inconsistencies. Completed for Sacramento State's Operating Systems course in Fall 2026.

## Problem

File-system metadata can become inconsistent when updates to directories, inodes, and allocation maps do not complete together. The inspector reconstructs reachable paths and compares independent metadata structures to detect corruption without writing to the source image. This demonstrates the low-level reasoning relevant to integrity checks and forensic analysis, not a production forensic imaging or repair utility.

## What I implemented

The instructor supplied the VSFS data structures in `vsfs.h`, the Makefile, eight binary image fixtures in `test_imgs/`, and the state structure, reading/bitmap helpers, and main orchestration in `statimg.c`. I implemented the five inspection functions:

- `validate_superblock`: verifies the fixed layout before trusting geometry.
- `check_block_ptr`: validates pointer range, allocation state and block ownership.
- `print_inode_blocks`: displays direct and single-indirect block references.
- `walk_dir`: recursively lists paths, counts directory references, detects dangling entries and guards against directory cycles.
- `check_all_inodes_and_blocks`: scans allocated inodes, compares allocation maps and link counts, and detects duplicate/leaked blocks and orphan inodes.

Course scaffolding is included with the instructor's express permission. The submitted C implementation and original fixtures are unchanged. The supplementary Python verification harness, evidence log and portfolio documentation were added during portfolio preparation with AI assistance.

## Architecture

The file system is split into 64 blocks of 1,024 bytes:

```text
0       1           2          3–6         7–63
Super   Inode map   Data map   Inode table Data region
```

1. Open the image read-only, validate the superblock, and load the bitmaps and inode table.
2. Traverse directory entries from inode 0, accumulating references by inode number. Count . and .. but do not recurse through those entries.
3. Scan each allocated inode once, validating direct and indirect pointers and comparing link counts. Scan the data bitmap for allocated blocks that have no owner.

Counting directory references separately from physical block ownership prevents two hard links to one inode from being mistaken for duplicate block ownership. A visited-directory array detects repeated directory traversal, and bounds checks prevent invalid block pointers from indexing bookkeeping arrays.

## Build and run

Requirements: GCC (C11 compiler), Make, and Python 3 for the supplementary test harness. Valgrind is optional.

```sh
make
./statimg test_imgs/clean.img
make test
python3 tests/verify_images.py
# Optional on systems with Valgrind installed:
make test-valgrind
```

Example output from the clean fixture:

```text
SUPERBLOCK blocks=64 inodes=64 data_start=7 data_blocks=57
ENTRY path=/a.txt inode=1 type=FILE size=120 links=2 blocks=[8]
ENTRY path=/docs inode=2 type=DIR size=128 links=2 blocks=[9]
ENTRY path=/docs/a_link.txt inode=1 type=FILE size=120 links=2 blocks=[8]
ENTRY path=/docs/big.bin inode=3 type=FILE size=10240 links=1 blocks=[10,11,12,13,14,15,16,17,18,19,20] indirect=18
STATUS clean
```

Return code: 0 (clean), 1 (detected corruption), 2 (usage or initial loading failure). The supplied Makefile intentionally ignores nonzero exits for the corrupt cases.

## Verification

On December 8, 2026, the original submitted implementation was rebuilt with GCC 14.2.0 and the supplied warning-as-error flags. The added harness confirmed the exact diagnostics, statuses and exit codes on all **eight** fixtures and checked SHA-256 hashes before and after inspection. A separate AddressSanitizer and UndefinedBehaviorSanitizer build also passed all eight cases without diagnostics; leak detection was disabled because the environment does not support LeakSanitizer. A course Valgrind run had previously reported no leaks on the clean fixture; Valgrind was not installed in the portfolio verification environment.

See [the complete verification log](evidence/verification.txt).

An important edge case is the supplied cycle image: `/docs/loop` targets root inode 0. The visited-directory guard reports the repeated traversal rather than hanging. Hard links to files still count as separate directory references, but their data blocks are checked only once.

## Limitations and next steps

This is an educational inspector for one small, fixed-layout, little-endian disk format. It does not repair data. The implementation currently skips some failed reads of directory and indirect blocks without a distinct error. A future version should explicitly report read failures, validate physical image size and malformed inode types, and test indirect directories. The fixture tests demonstrate expected behavior on the supplied cases, not exhaustive robustness for arbitrary untrusted images.
