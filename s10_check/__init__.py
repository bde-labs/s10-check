"""Validate one saved UPU S10 identifier."""


def evaluate(data: bytes) -> str:
    if len(data) > 64:
        return "error too-large\n"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(not (65 <= byte <= 90 or 48 <= byte <= 57) for byte in data):
        return "error bad-char\n"
    if len(data) != 13:
        return "error bad-length\n"
    for index, byte in enumerate(data):
        if index < 2 or index >= 11:
            valid = 65 <= byte <= 90
        else:
            valid = 48 <= byte <= 57
        if not valid:
            return "error bad-class\n"
    first, second = data[0], data[1]
    if not (first in b"ELMRUVCHBDNPZ" or
            (first == ord("Q") and second <= ord("M")) or
            (first == ord("A") and second >= ord("V")) or
            (first == ord("G") and second in b"AD")):
        return "error bad-indicator\n"
    total = sum(int(chr(byte)) * weight for byte, weight in
                zip(data[2:10], (8, 6, 4, 2, 3, 5, 9, 7)))
    result = 11 - total % 11
    digit = 0 if result == 10 else 5 if result == 11 else result
    if int(chr(data[10])) != digit:
        return "error bad-check\n"
    return "s10 " + data.decode("ascii") + "\n"
