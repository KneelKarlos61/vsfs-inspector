"""Portfolio verification harness: checks all eight course fixtures.

The fixtures and inspector scaffold were supplied by the course. This
additional harness was prepared during portfolio packaging.
"""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "test_imgs"
EXPECTED = {
    "bad_magic.img": (1, ["ERROR bad_superblock magic=0xdeadbeef", "STATUS corrupt errors=1"]),
    "clean.img": (0, ["STATUS clean"]),
    "cycle.img": (1, ["ERROR dir_cycle path=/docs/loop inode=0", "STATUS corrupt errors=1"]),
    "dir_links.img": (1, ["ERROR dangling_dirent path=/docs/ghost.txt inode=5",
                           "ERROR link_count_mismatch inode=1 expected=1 actual=2",
                           "STATUS corrupt errors=2"]),
    "dup_block.img": (1, ["ERROR duplicate_block block=10 first_inode=1 second_inode=3",
                          "STATUS corrupt errors=1"]),
    "leak_block.img": (1, ["ERROR leaked_block block=25", "STATUS corrupt errors=1"]),
    "orphan.img": (1, ["ERROR inode_bitmap_mismatch inode=4 bitmap=0 type=FILE",
                       "ERROR orphan_inode inode=4", "STATUS corrupt errors=2"]),
    "unmarked_block.img": (1, ["ERROR unmarked_block inode=3 block=20",
                               "STATUS corrupt errors=1"]),
}
CLEAN_ENTRIES = [
    "SUPERBLOCK blocks=64 inodes=64 data_start=7 data_blocks=57",
    "ENTRY path=/a.txt inode=1 type=FILE size=120 links=2 blocks=[8]",
    "ENTRY path=/docs inode=2 type=DIR size=128 links=2 blocks=[9]",
    "ENTRY path=/docs/a_link.txt inode=1 type=FILE size=120 links=2 blocks=[8]",
    "ENTRY path=/docs/big.bin inode=3 type=FILE size=10240 links=1 blocks=[10,11,12,13,14,15,16,17,18,19,20] indirect=18",
    "STATUS clean",
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    binary = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "statimg"
    before = {name: digest(FIXTURES / name) for name in EXPECTED}
    for name, (exit_code, expected) in EXPECTED.items():
        result = subprocess.run(
            [str(binary), str(FIXTURES / name)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        lines = result.stdout.splitlines()
        diagnostics = [line for line in lines if line.startswith(("ERROR ", "STATUS "))]
        if result.returncode != exit_code or diagnostics != expected or result.stderr:
            raise SystemExit(f"FAIL {name}: exit={result.returncode}\n{result.stdout}\n{result.stderr}")
        if name == "clean.img" and lines != CLEAN_ENTRIES:
            raise SystemExit(f"FAIL {name}: unexpected clean listing\n{result.stdout}")
        print(f"PASS {name}: exit={result.returncode}")
        for line in diagnostics:
            print(f"  {line}")
    for name, original_hash in before.items():
        if digest(FIXTURES / name) != original_hash:
            raise SystemExit(f"FAIL {name}: image changed")
    print("8/8 fixtures passed; all eight SHA-256 hashes unchanged.")


if __name__ == "__main__":
    main()
