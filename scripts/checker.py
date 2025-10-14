import asyncio
from enum import Enum
from pathlib import Path
import sys
from typing import Final


class TermColor(Enum):
    RED = "\033[91m"
    GREEN = "\033[92m"
    RESET = "\033[0m"


class TestsDir(Enum):
    SAME = "same"
    DIFF = "diff"


def add_color(message: str, color: TermColor) -> str:
    return f"{color.value}{message}{TermColor.RESET.value}"


MSG_OK: Final[str] = add_color("OK", TermColor.GREEN)
MSG_FAILED: Final[str] = add_color("FAILED", TermColor.RED)
MSG_PASSED: Final[str] = add_color("PASSED", TermColor.GREEN)

TEST_RC_FILE: Final[str] = "test.rc"
TEST_ARGS_FILE: Final[str] = "test.args"
TEST_IN_FILE: Final[str] = "test.in"
TEST_OUT_FILE: Final[str] = "test.out"
TEST_ERR_FILE: Final[str] = "test.err"


async def run_all_tests(test_dir: Path, utility: Path) -> int:
    failed_tests = 0
    for test in sorted(map(lambda p: p.stem, test_dir.iterdir())):
        rc_expected = int(Path.joinpath(test_dir, test, TEST_RC_FILE).read_text())
        with open(Path.joinpath(test_dir, test, TEST_ARGS_FILE)) as args_file:
            args = args_file.readlines()
        in_filepath = Path.joinpath(test_dir, test, TEST_IN_FILE)
        stdin_str = in_filepath.read_text().strip() if in_filepath.is_file() else ""
        out_filepath = Path.joinpath(test_dir, test, TEST_OUT_FILE)
        out_expected = out_filepath.read_text().strip() if out_filepath.is_file() else ""
        err_filepath = Path.joinpath(test_dir, test, TEST_ERR_FILE)
        err_expected = err_filepath.read_text().strip() if err_filepath.is_file() else ""
        rc_actual, out_actual, err_actual = await run_test(
            utility,
            args,
            stdin_str
        )
        if not validate_test(
            test,
            (rc_expected, rc_actual),
            (out_expected, out_actual),
            (err_expected, err_actual)
        ):
            failed_tests += 1
    return failed_tests


async def run_test(
    utility: Path,
    args: list[str],
    stdin_str: str,
) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        utility, *args,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout, stderr = await proc.communicate(stdin_str.encode("ascii"))
    rc = await proc.wait()
    out_text = stdout.decode("ascii", "replace").strip()
    err_text = stderr.decode("ascii", "replace").strip()
    if rc >= 128:
        rc -= 256
    return rc, out_text, err_text


def validate_test(
    test_name: str,
    rcs: tuple[int, int],
    outs: tuple[str, str],
    errs: tuple[str, str],
) -> bool:
    rc_expected, rc_actual = rcs
    if rc_expected != rc_actual:
        print(f"{MSG_FAILED} {test_name}: Return code {rc_expected} != {rc_actual}")
        return False
    out_expected, out_actual = outs
    if out_expected != out_actual:
        print(f"{MSG_FAILED} {test_name}: incorrect stdout")
        return False
    err_expected, err_actual = errs
    if err_expected != err_actual:
        print(f"{MSG_FAILED} {test_name}: incorrect stderr")
        return False
    print(f"{MSG_OK} {test_name}")
    return True


def main() -> int:
    utility = Path(sys.argv[1]).absolute()
    tests_dir = Path(sys.argv[2]).absolute()
    failed_tests: int = asyncio.run(run_all_tests(tests_dir, utility))
    if failed_tests > 0:
        print(f"{failed_tests} tests {MSG_FAILED}\n")
        return 1
    print(f"All tests {MSG_PASSED}\n")
    return 0


if __name__ == "__main__":
    rc = main()
    sys.exit(rc)
