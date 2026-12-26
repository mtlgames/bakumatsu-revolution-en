"""LZO1X decompression, the codec inside the game's .enc archives (docs/re/archives.md)."""


def decompress(src):
    """Unpack one LZO1X stream; returns (data, bytes of src consumed)."""
    out = bytearray()
    ip = 0
    state = 0  # literals carried by the last instruction: 0, 1-3, or 4 (a long literal run)

    def extend(base):
        nonlocal ip
        n = base
        while src[ip] == 0:
            n += 255
            ip += 1
        n += src[ip]
        ip += 1
        return n

    def literals(n):
        nonlocal ip
        out.extend(src[ip:ip + n])
        ip += n

    if src[0] > 17:
        n = src[0] - 17
        ip = 1
        literals(n)
        state = min(n, 4)
    while True:
        t = src[ip]
        ip += 1
        if t < 16:
            if state == 0:
                literals((t or extend(15)) + 3)
                state = 4
                continue
            dist = (t >> 2) + (src[ip] << 2) + (2049 if state == 4 else 1)
            ip += 1
            length = 3 if state == 4 else 2
            state = t & 3
        elif t >= 64:
            dist = ((t >> 2) & 7) + (src[ip] << 3) + 1
            ip += 1
            length = (t >> 5) + 1
            state = t & 3
        else:
            if t >= 32:
                length = (t & 31 or extend(31)) + 2
                base = 1
            else:
                length = (t & 7 or extend(7)) + 2
                base = 0x4000 + ((t & 8) << 11)
            v = src[ip] | src[ip + 1] << 8
            ip += 2
            dist = base + (v >> 2)
            state = v & 3
            if t < 32 and dist == 0x4000:  # end-of-stream marker
                return bytes(out), ip
        start = len(out) - dist
        if start < 0:
            raise ValueError(f"match before start of output at input {ip}")
        for i in range(length):
            out.append(out[start + i])
        literals(state)
