"""
Tests for the Grid class (periodic boundaries, adding, moving and finding agents).

AUTHOR:   AI-generated (Claude)
REVIEWER: Srujana Dunnara 
"""
import pytest

from grid import Grid


class Dummy:
    """A stand-in agent; Grid sets .x and .y on whatever it is given."""


class Other:
    """A second agent type, to test filtering by type."""


def test_wrap_coordinates_uses_periodic_boundaries():
    grid = Grid(10, 10)
    assert grid.wrap_coordinates(3, 4) == (3, 4)       # inside the grid: unchanged
    assert grid.wrap_coordinates(10, 0) == (0, 0)      # past the right edge comes back on the left
    assert grid.wrap_coordinates(-1, -1) == (9, 9)     # past the bottom left corner comes back top right
    assert grid.wrap_coordinates(23, 15) == (3, 5)


def test_add_move_and_remove_agent_update_its_location():
    grid = Grid(10, 10)
    agent = Dummy()
    grid.add_agent(agent, 2, 3)
    assert grid.get_location(agent) == (2, 3)
    assert (agent.x, agent.y) == (2, 3)
    assert grid.get_agents_at(2, 3) == [agent]

    grid.move_agent(agent, 5, -1)                      # y = -1 wraps to 9 on a height-10 grid
    assert grid.get_location(agent) == (5, 9)
    assert grid.get_agents_at(2, 3) == []

    grid.remove_agent(agent)
    assert agent not in grid.get_all_agents()
    with pytest.raises(ValueError):
        grid.get_location(agent)


def test_get_neighbors_returns_eight_locations_and_wraps_at_the_edge():
    grid = Grid(10, 10)
    inside = grid.get_neighbors(5, 5)
    assert len(inside) == 8
    assert (5, 5) not in inside
    assert set(inside) == {(x, y) for x in (4, 5, 6) for y in (4, 5, 6)} - {(5, 5)}

    corner = grid.get_neighbors(0, 0)
    assert len(set(corner)) == 8
    assert (9, 9) in corner and (1, 1) in corner and (9, 0) in corner


def test_get_agents_by_type_and_adding_an_agent_twice():
    grid = Grid(10, 10)
    a, b, c = Dummy(), Dummy(), Other()
    grid.add_agent(a, 0, 0)
    grid.add_agent(b, 1, 1)
    grid.add_agent(c, 1, 1)
    assert set(grid.get_agents_by_type(Dummy)) == {a, b}
    assert grid.get_agents_by_type(Other) == [c]
    with pytest.raises(ValueError):
        grid.add_agent(a, 5, 5)                        # the same agent cannot be added twice