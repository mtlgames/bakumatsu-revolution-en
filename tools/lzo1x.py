"""LZO1X, the codec inside the game's .enc archives (docs/re/archives.md).

compress() is a port of LZO 1.x lzo1x_1 (14-bit dictionary), which gives the game's own bytes."""


def compress(src):
    """Pack bytes as one LZO1X stream."""
    out = bytearray()
    size = len(src)
    anchor = 0  # start of the literals not written yet

    def count(n):  # a length that does not fit the instruction byte
        while n > 255:
            out.append(0)
            n -= 255
        out.append(n)

    def literals(start, end):
        t = end - start
        if not t:
            return
        if not out and end == size and t <= 238:  # a stream with no match at all
            out.append(17 + t)
        elif t <= 3:
            out[-2] |= t
        elif t <= 18:
            out.append(t - 3)
        else:
            out.append(0)
            count(t - 18)
        out.extend(src[start:end])

    if size > 13:
        table = [-1] * 0x4000
        ip = 4
        while ip < size - 13:
            key = (((((src[ip + 3] << 6) ^ src[ip + 2]) << 5) ^ src[ip + 1]) << 5) ^ src[ip]
            slot = ((0x21 * key) >> 5) & 0x3FFF
            found = None
            for second in (False, True):
                if second:
                    slot = (slot & 0x7FF) ^ 0x201F
                pos = table[slot]
                if pos < 0 or ip - pos > 0xBFFF:
                    break
                if ip - pos <= 0x800 or src[pos + 3] == src[ip + 3]:
                    if src[pos:pos + 3] == src[ip:ip + 3]:
                        found = pos
                    break
            table[slot] = ip
            if found is None:
                ip += 1
                continue
            literals(anchor, ip)
            dist = ip - found
            length = 3
            while length < 9 and src[found + length] == src[ip + length]:
                length += 1
            if length == 9:
                while ip + length < size and src[found + length] == src[ip + length]:
                    length += 1
            ip += length
            anchor = ip
            if length <= 8 and dist <= 0x800:
                dist -= 1
                out.append(((length - 1) << 5) | ((dist & 7) << 2))
                out.append(dist >> 3)
                continue
            if dist <= 0x4000:
                dist -= 1
                if length <= 33:
                    out.append(32 | (length - 2))
                else:
                    out.append(32)
                    count(length - 33)
            else:
                dist -= 0x4000
                high = (dist & 0x4000) >> 11
                if length <= 9:
                    out.append(16 | high | (length - 2))
                else:
                    out.append(16 | high)
                    count(length - 9)
            out.append((dist << 2) & 0xFC)
            out.append((dist >> 6) & 0xFF)
    literals(anchor, size)
    out.extend(b"\x11\x00\x00")
    return bytes(out)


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
