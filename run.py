"""Single entry point of the pipeline."""

import logging

from pipeline import gold, ingest, painel, profile, quality, silver


def main() -> None:
    """Run the pipeline steps in order, logging to the terminal."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingest.run()
    profile.run()
    silver.run()
    quality.run()
    gold.run()
    painel.run()


if __name__ == "__main__":
    main()
