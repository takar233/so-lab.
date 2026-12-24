"""Навчальна модель бронювання переговорної кімнати та тести."""
from dataclasses import dataclass

DAY_END = 480
MIN_BUFFER = 5

@dataclass(frozen=True)
class Booking:
    booking_id: str
    start: int
    end: int

class MeetingRoom:
    def __init__(self, buffer_minutes=MIN_BUFFER):
        if not isinstance(buffer_minutes, int) or isinstance(buffer_minutes, bool) or buffer_minutes < MIN_BUFFER:
            raise ValueError(f"Буфер має бути цілим числом не менше {MIN_BUFFER} хв")
        self.buffer = buffer_minutes
        self.bookings = {}
        self.journal = []

    def submit(self, booking):
        if not isinstance(booking, Booking):
            return self._log("", "rejected")
        if (not booking.booking_id or not isinstance(booking.start, int) or
            isinstance(booking.start, bool) or not isinstance(booking.end, int) or
            isinstance(booking.end, bool) or booking.start < 0 or
            booking.start >= booking.end or booking.end > DAY_END):
            return self._log(booking.booking_id, "rejected")
        old = self.bookings.get(booking.booking_id)
        if old is not None:
            return self._log(booking.booking_id, "duplicate-retry" if old == booking else "id-conflict")
        for current in self.bookings.values():
            # A gap equal to buffer is allowed; a smaller gap is a conflict.
            if booking.start < current.end + self.buffer and current.start < booking.end + self.buffer:
                return self._log(booking.booking_id, "conflict")
        self.bookings[booking.booking_id] = booking
        return self._log(booking.booking_id, "accepted")

    def _log(self, booking_id, status):
        self.journal.append({"id": booking_id, "status": status})
        return status


def run_tests():
    results = []
    def check(name, actual, expected):
        ok = actual == expected
        results.append((name, actual, expected, ok))
    r = MeetingRoom()
    check("T01 free booking", r.submit(Booking("A", 60, 120)), "accepted")
    r = MeetingRoom(); r.submit(Booking("A", 120, 180))
    check("T02 no buffer gap", r.submit(Booking("B", 180, 220)), "conflict")
    r = MeetingRoom(); r.submit(Booking("A", 120, 180))
    check("T03 exact five-minute gap", r.submit(Booking("B", 185, 220)), "accepted")
    r = MeetingRoom(); r.submit(Booking("A", 100, 160))
    check("T04 overlap", r.submit(Booking("B", 150, 200)), "conflict")
    check("T05 upper day boundary", MeetingRoom().submit(Booking("C", 450, 480)), "accepted")
    check("T06 invalid interval", MeetingRoom().submit(Booking("D", 70, 70)), "rejected")
    try:
        MeetingRoom(4); config = "accepted"
    except ValueError:
        config = "rejected"
    check("T07 buffer below minimum", config, "rejected")
    r = MeetingRoom(); b = Booking("E", 20, 40)
    r.submit(b); check("T08 identical retry", r.submit(b), "duplicate-retry")
    check("T09 ID conflict", r.submit(Booking("E", 60, 80)), "id-conflict")
    check("T10 journal", r.journal[-1], {"id": "E", "status": "id-conflict"})
    for name, actual, expected, ok in results:
        print(f'{"PASS" if ok else "FAIL"}: {name} | actual={actual} | expected={expected}')
    passed = sum(x[3] for x in results)
    print(f"Результат: {passed}/{len(results)} тестів пройдено")
    return passed == len(results)

if __name__ == "__main__":
    raise SystemExit(0 if run_tests() else 1)
