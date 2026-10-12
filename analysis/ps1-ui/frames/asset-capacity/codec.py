# SPDX-License-Identifier: MIT
"""Original host-side encoder for the bounded MSB-control LZ format.

This contains no game data. Optimal parsing covers all legal token lengths and
all 8 control-bit states; a longest match suffices within each distance class.
"""
from collections import defaultdict

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def decode(data, limit=65536):
    p = remaining = flags = 0
    out = bytearray()
    def byte():
        nonlocal p
        require(p < len(data), 'truncated input')
        v = data[p]; p += 1
        return v
    def bit():
        nonlocal remaining, flags
        if not remaining:
            flags, remaining = byte(), 8
        remaining -= 1
        return (flags >> remaining) & 1
    while True:
        if bit():
            require(len(out) < limit, 'output bound')
            out.append(byte()); continue
        if bit():
            token = (byte() << 8) | byte()
            distance = 8192 - (token >> 3)
            length = token & 7
            if length:
                length += 2
            else:
                length = byte()
                if not length:
                    return bytes(out), p
                length += 1
        else:
            length = 2 + (bit() << 1) + bit()
            distance = 256 - byte()
        require(0 < distance <= len(out), 'invalid distance')
        require(len(out) + length <= limit, 'output bound')
        for _ in range(length):
            out.append(out[-distance])

class Writer:
    def __init__(self):
        self.data = bytearray(); self.left = 0; self.control = None
    def bits(self, value, count):
        for shift in range(count - 1, -1, -1):
            if not self.left:
                self.control = len(self.data)
                self.data.append(0); self.left = 8
            self.left -= 1
            self.data[self.control] |= ((value >> shift) & 1) << self.left
    def payload(self, values):
        self.data.extend(values)

def matches(data):
    """Return exact maxima for short distance<=256 and long distance<=8192."""
    n = len(data); chains = defaultdict(list); result = []
    for i in range(n):
        key = data[i:i+2]
        entries = chains[key]
        short_len = long_len = 1; short_dist = long_dist = 0
        maximum = min(256, n-i)
        for j in reversed(entries):
            distance = i-j
            if distance > 8192:
                break
            # Distances >256 cannot improve the short class.
            goal = long_len if distance > 256 else min(long_len, short_len)
            if goal >= maximum or data[j:j+goal+1] != data[i:i+goal+1]:
                continue
            lo, hi = goal+1, maximum
            while lo < hi:
                mid = (lo+hi+1)//2
                if data[j:j+mid] == data[i:i+mid]:
                    lo = mid
                else:
                    hi = mid-1
            length = lo
            if length > long_len:
                long_len, long_dist = length, distance
            if distance <= 256 and min(length, 5) > short_len:
                short_len, short_dist = min(length, 5), distance
            if long_len == maximum and short_len == min(5, maximum):
                break
        entries.append(i)
        result.append((short_len,short_dist,long_len,long_dist))
    return result

def encode(data):
    require(len(data) <= 65536, 'encoder input bound')
    if not isinstance(data, bytes):
        data = bytes(data)
    n = len(data); found = matches(data)
    # r is remaining control bits in an already emitted control byte, 0..7.
    added = lambda r,k: (max(0,k-r)+7)//8
    dp = [[0]*8 for _ in range(n+1)]
    choice = [[None]*8 for _ in range(n)]
    for r in range(8):
        dp[n][r] = 3 + added(r,2)  # 01 + two offset bytes + zero terminator
    for i in range(n-1,-1,-1):
        short, sd, longest, ld = found[i]
        for r in range(8):
            next_r = (r-1)%8
            best = 1 + added(r,1) + dp[i+1][next_r]
            selected = (1,0,0)
            for length in range(2,short+1):
                cost = 1 + added(r,4) + dp[i+length][(r-4)%8]
                if cost < best:
                    best, selected = cost, (length,sd,1)
            for length in range(3,min(9,longest)+1):
                cost = 2 + added(r,2) + dp[i+length][(r-2)%8]
                if cost < best:
                    best, selected = cost, (length,ld,2)
            # Length 2 extended tokens are legal but never cheaper than two
            # literals; including them makes the optimality domain explicit.
            for length in ([2] if longest >= 2 else []) + list(range(10,longest+1)):
                cost = 3 + added(r,2) + dp[i+length][(r-2)%8]
                if cost < best:
                    best, selected = cost, (length,ld,3)
            dp[i][r], choice[i][r] = best, selected
    w = Writer(); i = r = 0
    counts = {'literal':0,'short':0,'long':0,'extended':0}
    while i < n:
        length, distance, kind = choice[i][r]
        if kind == 0:
            w.bits(1,1); w.payload([data[i]]); k = 1; counts['literal'] += 1
        elif kind == 1:
            w.bits(length-2,4); w.payload([256-distance]); k = 4; counts['short'] += 1
        else:
            w.bits(1,2)
            token = ((8192-distance)<<3) | (length-2 if kind == 2 else 0)
            w.payload([token>>8,token&255])
            if kind == 3:
                w.payload([length-1])
            k = 2; counts['long' if kind==2 else 'extended'] += 1
        r = (r-k)%8; i += length
    w.bits(1,2); w.payload([0,0,0])
    encoded = bytes(w.data)
    require(len(encoded) == dp[0][0], 'cost mismatch')
    require(decode(encoded) == (data,len(encoded)), 'roundtrip mismatch')
    return encoded, counts
