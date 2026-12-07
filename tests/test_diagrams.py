"""The diagram generator: every kind renders, and the safety checks actually refuse bad input."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Layer,
    Link,
    Msg,
    Node,
    Note,
    Pulse,
    Row,
    Sequence,
    Stack,
    Step,
)


def valid_xml(svg: str) -> ET.Element:
    return ET.fromstring(svg)


def two_node_flow(**kwargs) -> Flow:
    return Flow(
        name="t",
        title="t",
        nodes=[Node("a", "A", 0, 0), Node("b", "B", 1, 0, "violet")],
        steps=[Go("a", "b", "A sends to B.")],
        **kwargs,
    )


def test_flow_renders_valid_svg_with_animation():
    svg = two_node_flow().render()
    root = valid_xml(svg)
    assert root.tag.endswith("svg")
    assert "<animateMotion" in svg, "a Go step should send a dot along the arrow"


def test_flow_static_picture_is_complete_without_animation():
    # Nodes and arrows have no opacity="0" base state, so viewers without SMIL still see them.
    svg = two_node_flow().render()
    assert svg.count('opacity="0"') >= 1  # overlays start hidden...
    assert "A</text>" in svg and "B</text>" in svg  # ...but the boxes are always drawn


def test_parallel_arrows_between_same_boxes_get_separate_lanes():
    flow = Flow(
        name="t",
        title="t",
        nodes=[Node("a", "A", 0, 0), Node("b", "B", 1.5, 0, "violet")],
        steps=[Go("a", "b", "one", label="request"), Go("b", "a", "two", label="response")],
    )
    svg = flow.render()  # would raise if the two labels overlapped
    assert svg.count('<path d="M') >= 2


def test_arrow_through_another_box_is_rejected():
    flow = Flow(
        name="t",
        title="t",
        nodes=[Node("a", "A", 0, 0), Node("b", "B", 1, 0), Node("c", "C", 2, 0)],
        steps=[Go("a", "c", "this arrow crosses B")],
    )
    with pytest.raises(ValueError, match="runs through the box 'b'"):
        flow.render()


def test_unknown_node_is_rejected():
    with pytest.raises(ValueError, match="unknown node"):
        Flow(
            name="t", title="t", nodes=[Node("a", "A", 0, 0)], steps=[Go("a", "zzz", "x")]
        ).render()


def test_caption_longer_than_two_lines_is_rejected():
    flow = Flow(
        name="t",
        title="t",
        nodes=[Node("a", "A", 0, 0), Node("b", "B", 1, 0)],
        steps=[Go("a", "b", "word " * 80)],
    )
    with pytest.raises(ValueError, match="caption too long"):
        flow.render()


def test_diagram_that_is_too_wide_is_rejected():
    nodes = [Node(str(i), f"Node {i}", i, 0) for i in range(6)]
    steps: list[Step] = [Go(str(i), str(i + 1), "x") for i in range(5)]
    with pytest.raises(ValueError, match="wide"):
        Flow(name="t", title="t", nodes=nodes, steps=steps, col_w=260).render()


def test_pulse_and_link_steps():
    flow = Flow(
        name="t",
        title="t",
        nodes=[Node("a", "A", 0, 0), Node("b", "B", 1, 0)],
        links=[Link("b", "a", dashed=True)],
        steps=[Pulse("a", "A thinks."), Go("a", "b", "A then sends.")],
    )
    valid_xml(flow.render())


def test_sequence_renders_and_rejects_labels_wider_than_the_arrow():
    seq = Sequence(
        name="t",
        title="t",
        gap=300,
        actors=[Actor("a", "A"), Actor("b", "B", "violet")],
        steps=[
            Msg("a", "b", "hello", "A says hello."),
            Note("b", "thinking", "B thinks."),
            Msg("b", "b", "self", "B talks to itself."),
        ],
    )
    valid_xml(seq.render())
    too_long = Sequence(
        name="t",
        title="t",
        gap=120,
        actors=[Actor("a", "A"), Actor("b", "B")],
        steps=[Msg("a", "b", "a very long message label indeed", "caption")],
    )
    with pytest.raises(ValueError, match="wider than its arrow"):
        too_long.render()


def test_chips_wrap_long_rows_instead_of_growing_wider():
    chips = [Chip(f"token_number_{i}") for i in range(14)]
    svg = Chips(name="t", title="t", rows=[Row("row", chips, "Many chips.")]).render()
    valid_xml(svg)
    width = float(svg.split('viewBox="0 0 ')[1].split(" ")[0])
    assert width <= 980


def test_stack_renders():
    valid_xml(
        Stack(
            name="t", title="t", layers=[Layer("top", caption="c1"), Layer("bottom", caption="c2")]
        ).render()
    )


def test_unknown_colour_is_rejected():
    with pytest.raises(ValueError, match="unknown color"):
        Flow(
            name="t", title="t", nodes=[Node("a", "A", 0, 0, "chartreuse")], steps=[Pulse("a", "x")]
        ).render()
