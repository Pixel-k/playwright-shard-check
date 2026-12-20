"""Make the source checkout available to the standalone developer scripts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from blobcheck import read_slot as read_slot
from demo import passing_ids as passing_ids
from shardcheck import check as check
from shardcheck import check_plan as check_plan
from shardcheck import matrix as matrix
