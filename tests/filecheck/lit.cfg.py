from pathlib import Path
import shlex
import sys

import lit.formats

config.name = "float-file-comparison"
config.test_format = lit.formats.ShTest(execute_external=False)
config.suffixes = [".test"]
config.test_source_root = str(Path(__file__).parent)

python = shlex.quote(sys.executable)
checker = shlex.quote(str(Path(__file__).parents[2] / "scripts" / "compare_files.py"))
config.substitutions.append(("%compare", f"{python} {checker}"))
config.substitutions.append(("%FileCheck", f"{python} -m filecheck"))
