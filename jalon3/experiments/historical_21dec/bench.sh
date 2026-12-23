set -eu
python compare.py
g++ -O2 -std=c++11 replay.cpp -o ./replay
python -c 'import csv; [print(*[r[k] for k in ("vrms_v","irms_a","power_w","temp_c","compact")]) for r in csv.DictReader(open("test_predictions.csv"))]' | ./replay
