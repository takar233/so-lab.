"""Експеримент: змінюємо буфер та кількість заявок-конфліктів."""
from acceptance import MeetingRoom, Booking
import csv, time
from pathlib import Path

OUT = Path(__file__).with_name("experiment_results.csv")

def run_case(buffer, conflict_count):
    # Кожна заявка перевіряється в окремому екземплярі з однаковою базою,
    # щоб конфлікти між тестовими заявками не спотворювали результат.
    started = time.perf_counter()
    statuses = []
    for i in range(conflict_count):
        room = MeetingRoom(buffer)
        room.submit(Booking(f"BASE{i}", 120, 180))
        statuses.append(room.submit(Booking(f"TRY{i}", 180, 220)))
    elapsed_ms = (time.perf_counter() - started) * 1000
    conflicts = statuses.count("conflict")
    return elapsed_ms, conflicts, len(statuses)

def main():
    rows = []
    for buffer in (5, 10):
        for count in (10, 50, 100):
            elapsed, conflicts, total = run_case(buffer, count)
            rows.append({"buffer_minutes": buffer, "requests": total,
                         "conflicts_detected": conflicts,
                         "elapsed_ms": f"{elapsed:.3f}",
                         "expected_conflicts": total,
                         "result": "PASS" if conflicts == total else "CHECK"})
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    print("Експеримент завершено. Фактичні результати:")
    for row in rows: print(row)
    print(f"Результати записано у {OUT.name}")

if __name__ == "__main__": main()
