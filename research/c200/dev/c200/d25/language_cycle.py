"""Validate one Down-key traversal. A cycle only describes this menu instance."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from dev.c200.native import guide, screen

KNOWN = frozenset(guide.ENDONYMS.values())


def read_page(ppm, language, models):
    """Retry unread slots in one image, only with exact native names.

    Both base segmentations must see a title and the same complete geometry.
    A secondary model must locate that entire grid independently. Count only
    its own endonym, without fuzzy matching, translating or caching results.
    """
    grids = [
        guide.grid(guide.box_rows(screen.read_text(ppm, language, mode, boxes=True)))
        for mode in (6, 11)
    ]
    if not grids[0] or len(grids[0]) != len(grids[1]):
        return []
    one, two = grids
    if any(x and y and x != y for x, y in zip(one, two, strict=True)):
        return []
    if all(one) and one == two:
        return list(one) if len(set(one)) == len(one) else []
    # A lone guess from one segmentation also needs the native model.
    votes = [{x} if x and x == y else set() for x, y in zip(one, two, strict=True)]

    def identify(code):
        text = screen.read_text(ppm, code, 6, boxes=True, single_model=True)
        return code, guide.grid(guide.box_rows(text), title=False)

    codes = sorted(k for k in KNOWN if guide.TITLES[k][0] in models)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for code, grid in pool.map(identify, codes):
            if len(grid) == len(votes):
                for i, name in enumerate(grid):
                    if name == code:
                        votes[i].add(code)
    if any(len(cell) != 1 for cell in votes):
        return []
    result = [next(iter(cell)) for cell in votes]
    if any(x and x != result[i] for grid in grids for i, x in enumerate(grid)):
        return []
    return result if len(set(result)) == len(result) else []


@dataclass(frozen=True)
class View:
    rows: tuple[str, ...]
    row: int

    @property
    def selected(self):
        return self.rows[self.row]

    def valid(self):
        return (
            2 <= len(self.rows) <= 7
            and len(set(self.rows)) == len(self.rows)
            and KNOWN.issuperset(self.rows)
            and type(self.row) is int
            and 0 <= self.row < len(self.rows)
        )


def inspect(read, down):
    """Read complete ordered views. Stop on the first contradiction, without more keys.

    Only three transitions are understood: advancing on a fixed screen,
    scrolling the window one line, and wrapping from the end to the top.
    Every visible row must have been highlighted exactly once before returning
    to the initial selection. A scroll may put that selection on a new row.
    """
    first = read()
    if not first or not first.valid():
        return []
    visited = [first.selected]
    views = [first]
    wrap = None
    for _ in range(len(KNOWN)):
        down()
        cur = read()
        prev = views[-1]
        if not cur or not cur.valid() or len(cur.rows) != len(first.rows):
            return []
        if cur.row == 0:
            if wrap is not None or prev.row != len(prev.rows) - 1:
                return []
            wrap = len(visited)
        elif cur.row == prev.row + 1:
            if cur.rows != prev.rows:
                return []
        elif cur.row == prev.row:
            if prev.rows[1:] != cur.rows[:-1]:
                return []
        else:
            return []
        views.append(cur)
        if cur.selected == first.selected:
            if wrap is None or len(visited) < len(first.rows):
                return []
            # Reconstruct the linear menu using the single observed wrap.
            # Reject early loops, conflicting neighbours and any unseen item.
            order = visited[wrap:] + visited[:wrap]
            for view in views:
                start = order.index(view.selected) - view.row
                if (
                    start < 0
                    or tuple(order[start : start + len(view.rows)]) != view.rows
                ):
                    return []
            return order
        if cur.selected in visited or len(visited) == len(KNOWN):
            return []
        visited.append(cur.selected)
    return []
