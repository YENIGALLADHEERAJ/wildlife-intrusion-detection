"""Check that SpeciesNet loads and runs on one photo: python check_model.py PHOTO"""

import json
import sys
import time

from speciesnet import DEFAULT_MODEL, SpeciesNet


def main(path: str) -> None:
    model = SpeciesNet(DEFAULT_MODEL)
    start = time.time()
    result = model.predict(
        filepaths=[path], run_mode="single_thread", progress_bars=False
    )
    seconds = time.time() - start
    print(json.dumps(result, indent=2))
    print(f"predict took {seconds:.1f} seconds")


if __name__ == "__main__":
    main(sys.argv[1])
