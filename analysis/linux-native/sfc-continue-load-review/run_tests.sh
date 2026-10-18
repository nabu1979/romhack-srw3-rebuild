#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B test_card_reader.py
python3 -B verify_static.py
python3 -B compare_cards.py
