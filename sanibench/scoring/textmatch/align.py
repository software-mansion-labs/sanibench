"""Aligning an answer with its input: the longest common subsequence of the two token lists, which
tokens of the original the answer kept, where, and what it has in place of a stretch of the
original."""

from bisect import bisect_left, bisect_right
from typing import NamedTuple

from sanibench.scoring.textmatch.words import TOKEN, identifying
from sanibench.text import normalize

Anchor = tuple[int, int, int, int]


class _Sides(NamedTuple):
    """The two token lists to match: the original's `a` and the answer's `b`, whether each token of
    `a` stands in a label (`where`), and the characters around each token of `a` (`around`) and of
    `b` (`beside`)."""

    a: list[str]
    b: list[str]
    where: list[bool]
    around: list[tuple[str, str]]
    beside: list[tuple[str, str]]


def align(
    original: str, output: str, labelled: list[tuple[int, int]]
) -> tuple[list[tuple[int, int]], list[Anchor]]:
    """Match tokens: (kept ranges, anchors); `labelled` breaks ties."""
    spans = [m.span() for m in TOKEN.finditer(original)]
    found = _matched(original, output, labelled, spans)
    edges = {edge for start, end in labelled for edge in (start, end)}
    kept = set(found[0])
    parts = [part for span in spans for part in ([span] if span in kept else _cut(span, edges))]
    return found if len(parts) == len(spans) else _matched(original, output, labelled, parts)


def _cut(span: tuple[int, int], edges: set[int]) -> list[tuple[int, int]]:
    """The token at `span` cut where a label begins or ends inside it."""
    start, end = span
    inside = sorted(edge for edge in edges if start < edge < end)
    return list(zip([start, *inside], [*inside, end], strict=True))


def _matched(
    original: str, output: str, labelled: list[tuple[int, int]], spans: list[tuple[int, int]]
) -> tuple[list[tuple[int, int]], list[Anchor]]:
    """`align` on the original's tokens at `spans`."""
    tokens = [(start, end, normalize(original[start:end])) for start, end in spans]
    written = list(TOKEN.finditer(output))
    a, b = [token for *_, token in tokens], [normalize(m.group(0)) for m in written]
    where = [any(s < end and start < e for s, e in labelled) for start, end, _ in tokens]
    around = [(original[s - 1 : s], original[e : e + 1]) for s, e, _ in tokens]
    beside = [(output[m.start() - 1 : m.start()], output[m.end() : m.end() + 1]) for m in written]
    anchors: list[Anchor] = []
    for i, j in _repair(_Sides(a, b, where, around, beside), common(a, b)):
        match = written[j]
        anchors.append((*tokens[i][:2], match.start(), match.end()))
    return [anchor[:2] for anchor in anchors], anchors


def _repair(sides: _Sides, pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Among equally long matches, move a labelled word to its copy with the same neighbours: an
    identifying word whose neighbours differ to a labelled copy, one whose neighbours are the same
    to an unlabelled copy, as the mask of the label is then exact."""
    pairs = list(pairs)
    matched = {i for i, _ in pairs}
    for t, (i, _) in enumerate(pairs):
        if not sides.where[i]:
            continue
        run = _joined(pairs, t, sides.where) if identifying(sides.a[i]) else [t]
        if free := _shifts(sides, pairs, matched, t, run):
            shift = min(free, key=abs)
            matched -= {pairs[s][0] for s in run}
            for s in run:
                pairs[s] = (pairs[s][0] + shift, pairs[s][1])
                matched.add(pairs[s][0])
    return pairs


def _shifts(
    sides: _Sides, pairs: list[tuple[int, int]], matched: set[int], t: int, run: list[int]
) -> list[int]:
    """The shifts by which the `run` of matches around pairs[t] may move to equal tokens of the
    original that no other match holds, between the matches before and after it."""
    a, b, where, around, beside = sides
    i, j = pairs[t]
    exact = identifying(a[i])
    inside = exact and around[i] != beside[j]
    low = pairs[run[0] - 1][0] if run[0] else -1
    high = pairs[run[-1] + 1][0] if run[-1] + 1 < len(pairs) else len(a)
    own = {pairs[s][0] for s in run}
    wanted = [
        k - i
        for k in range(low + 1, high)
        if a[k] == b[j] and where[k] == inside and (not exact or around[k] == beside[j])
    ]
    return [
        shift
        for shift in wanted
        if all(
            low < pairs[s][0] + shift < high
            and a[pairs[s][0] + shift] == b[pairs[s][1]]
            and where[pairs[s][0] + shift] == inside
            and (pairs[s][0] + shift not in matched or pairs[s][0] + shift in own)
            for s in run
        )
    ]


def _joined(pairs: list[tuple[int, int]], t: int, where: list[bool]) -> list[int]:
    """The indices of pairs[t] and of the labelled matches next to it in both texts."""
    first = last = t
    while first and pairs[first - 1] == (pairs[first][0] - 1, pairs[first][1] - 1):
        if not where[pairs[first - 1][0]]:
            break
        first -= 1
    while last + 1 < len(pairs) and pairs[last + 1] == (pairs[last][0] + 1, pairs[last][1] + 1):
        if not where[pairs[last + 1][0]]:
            break
        last += 1
    return list(range(first, last + 1))


def window(output: str, anchors: list[Anchor], start: int, end: int) -> str:
    """What the output has in place of original[start:end]: between the matched tokens around it."""
    before = bisect_right([a[1] for a in anchors], start)
    after = bisect_left([a[0] for a in anchors], end)
    low = anchors[before - 1][3] if before else 0
    high = anchors[after][2] if after < len(anchors) else len(output)
    if before < len(anchors) and anchors[before][0] < start < anchors[before][1]:
        a, _, b, c = anchors[before]
        low = min(b + start - a, c)
    if after and anchors[after - 1][0] < end < anchors[after - 1][1]:
        a, _, b, c = anchors[after - 1]
        high = max(min(b + end - a, c), low)
    return output[low:high]


def stretch(anchors: list[Anchor], start: int, end: int) -> tuple[int, int]:
    """The original's span whose place `window` shows (end -1: to the end of the text)."""
    before = bisect_right([a[1] for a in anchors], start)
    after = bisect_left([a[0] for a in anchors], end)
    low = anchors[before - 1][1] if before else 0
    high = anchors[after][0] if after < len(anchors) else -1
    return low, high


def common(a: list[str], b: list[str]) -> list[tuple[int, int]]:
    """Pairs of a longest common subsequence: Myers' diff, not difflib's longest block first."""
    pairs: list[tuple[int, int]] = []
    _diff(a, b, 0, len(a), 0, len(b), pairs)
    return _beside(a, b, pairs)


def _beside(a: list[str], b: list[str], pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Among equal matches, the token next to its neighbour's ("z siedzibą", not "sp. z o.o.")."""
    pairs = list(pairs)
    for t in range(1, len(pairs)):
        (pi, pj), (i, j) = pairs[t - 1], pairs[t]
        if j == pj + 1 and i > pi + 1 and a[pi + 1] == b[j]:
            pairs[t] = (pi + 1, j)
    for t in range(len(pairs) - 2, -1, -1):
        (i, j), (ni, nj) = pairs[t], pairs[t + 1]
        joined = t > 0 and pairs[t - 1] == (i - 1, j - 1)
        if not joined and nj == j + 1 and ni > i + 1 and a[ni - 1] == b[j]:
            pairs[t] = (ni - 1, j)
    return pairs


def _diff(a, b, a0: int, a1: int, b0: int, b1: int, pairs: list) -> None:
    """A common start and end are in every LCS."""
    while a0 < a1 and b0 < b1 and a[a0] == b[b0]:
        pairs.append((a0, b0))
        a0, b0 = a0 + 1, b0 + 1
    tail = []
    while a0 < a1 and b0 < b1 and a[a1 - 1] == b[b1 - 1]:
        a1, b1 = a1 - 1, b1 - 1
        tail.append((a1, b1))
    if a0 < a1 and b0 < b1 and (split := _middle(a, b, a0, a1, b0, b1)):
        _diff(a, b, a0, split[0], b0, split[1], pairs)
        _diff(a, b, split[0], a1, split[1], b1, pairs)
    pairs.extend(reversed(tail))


def _reach(path: list[int], i: int, k: int, d: int) -> int:
    """How far along diagonal k (index i) a path of `d` edits goes: on from the better neighbour."""
    down = k == -d or (k != d and path[i - 1] < path[i + 1])
    return path[i + 1] if down else path[i - 1] + 1


def _middle(a, b, a0: int, a1: int, b0: int, b1: int) -> tuple[int, int] | None:
    """The middle snake of a[a0:a1] and b[b0:b1] (Myers); None when nothing is common."""
    n, m = a1 - a0, b1 - b0
    most = (n + m + 1) // 2
    size = 2 * most + 2
    forward, backward = [-1] * size, [-1] * size
    forward[most + 1] = backward[most + 1] = 0
    delta = n - m
    odd = delta % 2 != 0
    f_start = f_end = b_start = b_end = 0
    for d in range(most):
        for k in range(-d + f_start, d + 1 - f_end, 2):
            i = most + k
            x = _reach(forward, i, k, d)
            y = x - k
            while x < n and y < m and a[a0 + x] == b[b0 + y]:
                x, y = x + 1, y + 1
            forward[i] = x
            if x > n:
                f_end += 2
            elif y > m:
                f_start += 2
            elif odd:
                j = most + delta - k
                if 0 <= j < size and backward[j] != -1 and x >= n - backward[j]:
                    return a0 + x, b0 + y
        for k in range(-d + b_start, d + 1 - b_end, 2):
            i = most + k
            x = _reach(backward, i, k, d)
            y = x - k
            while x < n and y < m and a[a0 + n - x - 1] == b[b0 + m - y - 1]:
                x, y = x + 1, y + 1
            backward[i] = x
            if x > n:
                b_end += 2
            elif y > m:
                b_start += 2
            elif not odd:
                j = most + delta - k
                if 0 <= j < size and forward[j] != -1 and forward[j] >= n - x:
                    return a0 + forward[j], b0 + forward[j] - (j - most)
    return None
