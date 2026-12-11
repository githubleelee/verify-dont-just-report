"""Core data model for pycaption.

Defines the intermediate representation used by all readers and writers:
CaptionSet -> CaptionList -> Caption -> CaptionNode.  Also provides the
CaptionConverter orchestrator and base classes for readers/writers.
"""

from datetime import timedelta
from numbers import Number

from .exceptions import CaptionReadError, CaptionReadTimingError




class CaptionNode:
    """
    A single node within a caption, representing either
    text, a style, or a linebreak.

    Rules:
        1. All nodes should have the property layout_info set.
        The value None means specifically that no positioning information
        should be specified. Each reader is to supply its own default
        values (if necessary) when reading their respective formats.
    """

    TEXT = 1
    STYLE = 2
    BREAK = 3

    def __init__(
        self, type_, layout_info=None, content=None, start=None, position=None
    ):
        """
        :type type_: int
        :type layout_info: Layout
        """
        self.type_ = type_
        self.content = content
        self.position = position

        # Boolean. Marks the beginning/ end of a Style node.
        self.start = start
        self.layout_info = layout_info

    def __repr__(self):
        t = self.type_

        if t == CaptionNode.TEXT:
            return repr(self.content)
        elif t == CaptionNode.BREAK:
            return repr("BREAK")
        elif t == CaptionNode.STYLE:
            return repr(f"STYLE: {self.start} {self.content}")
        else:
            raise RuntimeError(f"Unknown node type: {t}")

    @staticmethod
    def create_text(text, layout_info=None, position=None):
        """Create a TEXT node with the given content string."""
        return CaptionNode(
            type_=CaptionNode.TEXT,
            layout_info=layout_info,
            position=position,
            content=text,
        )

    @staticmethod
    def create_style(start, content, layout_info=None):
        """Create a STYLE node (start=True opens, start=False closes)."""
        return CaptionNode(
            type_=CaptionNode.STYLE,
            layout_info=layout_info,
            content=content,
            start=start,
        )

    @staticmethod
    def create_break(layout_info=None, content=None):
        """Create a BREAK (line-break) node."""
        return CaptionNode(
            type_=CaptionNode.BREAK, layout_info=layout_info, content=content
        )


class Caption:
    """
    A single caption, including the time and styling information
    for its display.
    """

    def __init__(self, start, end, nodes, style=None, layout_info=None):
        """
        Initialize the Caption object
        :param start: The start time in microseconds
        :type start: int
        :param end: The end time in microseconds
        :type end: int
        :param nodes: A list of CaptionNodes
        :type nodes: list
        :param style: A dictionary with CSS-like styling rules
        :type style: dict
        :param layout_info: A Layout object with the necessary positioning
            information
        :type layout_info: Layout
        """
        if not isinstance(start, Number):
            raise CaptionReadTimingError(
                "Captions must be initialized with a valid start time"
            )
        if not isinstance(end, Number):
            raise CaptionReadTimingError(
                "Captions must be initialized with a valid end time"
            )
        if not nodes:
            raise CaptionReadError("Node list cannot be empty")
        self.start = start
        self.end = end
        self.nodes = nodes
        self.style = style or {}
        self.layout_info = layout_info
        self.caption_mode = None
        self.roll_up_rows = None

    def format_start(self, msec_separator=None):
        """Format start time as HH:MM:SS.mmm string.

        :param msec_separator: Character between seconds and milliseconds
            (default '.').
        :rtype: str
        """
        return self._format_timestamp(self.start, msec_separator)

    def format_end(self, msec_separator=None):
        """Format end time as HH:MM:SS.mmm string.

        :param msec_separator: Character between seconds and milliseconds
            (default '.').
        :rtype: str
        """
        return self._format_timestamp(self.end, msec_separator)

    def __repr__(self):
        return repr(f"{self.format_start()} --> {self.format_end()}\n{self.get_text()}")

    def get_text_nodes(self):
        """Return list of text content strings (with '\\n' for breaks).

        :rtype: list[str]
        """
        return [
            node.content if node.type_ == CaptionNode.TEXT else "\n"
            for node in self.nodes
            if node.type_ in (CaptionNode.TEXT, CaptionNode.BREAK)
        ]

    def get_text(self):
        """Return the plain text content of this caption (no markup).

        :rtype: str
        """
        return "".join(self.get_text_nodes()).strip()

    @staticmethod
    def _format_timestamp(microseconds, msec_separator=None):
        """Convert microseconds to HH:MM:SS{sep}mmm string."""
        duration = timedelta(microseconds=microseconds)
        hours, rem = divmod(duration.seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        milliseconds = duration.microseconds // 1000
        return (
            f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            f"{msec_separator or '.'}{milliseconds:03d}"
        )


class CaptionList(list):
    """A list of captions with a layout object attached to it"""

    def __init__(self, iterable=None, layout_info=None):
        """
        :param iterable: An iterator used to populate the caption list
        :param Layout layout_info: A Layout object with the positioning info
        """
        self.layout_info = layout_info
        args = [iterable] if iterable else []
        super().__init__(*args)

    def __getitem__(self, y):
        item = list.__getitem__(self, y)
        if isinstance(item, Caption):
            return item
        return CaptionList(item, layout_info=self.layout_info)

    def __add__(self, value):
        add_is_safe = (
            not hasattr(value, "layout_info")
            or not value.layout_info
            or self.layout_info == value.layout_info
        )
        if add_is_safe:
            return CaptionList(list.__add__(self, value), layout_info=self.layout_info)
        else:
            raise ValueError(
                "Cannot add CaptionList objects with different layout_info"
            )

    def __mul__(self, other):
        return CaptionList(list.__mul__(self, other), layout_info=self.layout_info)

    __rmul__ = __mul__



def merge_caption_list(captions):
    """Merge consecutive captions with identical start/end times into one."""
    if not captions:
        return CaptionList()
    last_caption = None
    concurrent_captions = CaptionList()
    merged_captions = CaptionList()
    for caption in captions:
        if last_caption:
            last_timespan = last_caption.start, last_caption.end
            current_timespan = caption.start, caption.end
            if current_timespan == last_timespan:
                concurrent_captions.append(caption)
                last_caption = caption
                continue
            else:
                merged_captions.append(_merge_group(concurrent_captions))
        concurrent_captions = [caption]
        last_caption = caption

    if concurrent_captions:
        merged_captions.append(_merge_group(concurrent_captions))
    return merged_captions


def _merge_group(captions):
    """Merge a group of captions into one, keeping the first caption's timing."""
    new_nodes = []
    for caption in captions:
        if new_nodes:
            new_nodes.append(CaptionNode.create_break())
        new_nodes.extend(caption.nodes)
    return Caption(captions[0].start, captions[0].end, new_nodes, captions[0].style)
