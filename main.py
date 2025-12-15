import argparse
import os
import random
import textwrap
from dataclasses import dataclass, field
from typing import List, Set, Tuple

Coordinate = Tuple[int, int]


def clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(value, upper))


@dataclass
class EchoTrail:
    """Tracks the player's past positions and exposes a delayed echo."""

    delay: int = 2
    history: List[Coordinate] = field(default_factory=list)
    echo_position: Coordinate = (-1, -1)

    def record(self, position: Coordinate) -> None:
        self.history.append(position)
        if len(self.history) > self.delay:
            self.echo_position = self.history[-(self.delay + 1)]

    def collides_with(self, position: Coordinate) -> bool:
        return position == self.echo_position


@dataclass
class EchoMaze:
    size: int = 7
    obstacle_count: int = 7
    seed: int = 42

    player: Coordinate = field(init=False)
    goal: Coordinate = field(init=False)
    obstacles: Set[Coordinate] = field(init=False)
    echo_trail: EchoTrail = field(default_factory=EchoTrail)
    moves_taken: int = field(default=0)
    max_moves: int = 40

    def __post_init__(self) -> None:
        rng = random.Random(self.seed)
        open_cells = [(r, c) for r in range(self.size) for c in range(self.size)]
        self.player = rng.choice(open_cells)
        open_cells.remove(self.player)

        self.goal = rng.choice(open_cells)
        open_cells.remove(self.goal)

        rng.shuffle(open_cells)
        self.obstacles = set(open_cells[: self.obstacle_count])

        # Ensure player and goal cells are never obstacles
        self.obstacles.discard(self.player)
        self.obstacles.discard(self.goal)

    def display(self) -> str:
        lines = ["Echo Maze: reach G before your echo catches you!", ""]
        for r in range(self.size):
            row = []
            for c in range(self.size):
                cell = (r, c)
                if cell == self.player:
                    row.append("P")
                elif cell == self.goal:
                    row.append("G")
                elif cell == self.echo_trail.echo_position:
                    row.append("e")
                elif cell in self.obstacles:
                    row.append("#")
                else:
                    row.append(".")
            lines.append(" ".join(row))
        lines.append("")
        lines.append(
            f"Moves: {self.moves_taken}/{self.max_moves} | "
            f"Echo delay: {self.echo_trail.delay} | Seed: {self.seed}"
        )
        lines.append("Enter a direction (W/A/S/D) or Q to quit.")
        return "\n".join(lines)

    def move_player(self, direction: str) -> None:
        dr, dc = {
            "w": (-1, 0),
            "a": (0, -1),
            "s": (1, 0),
            "d": (0, 1),
        }[direction]

        nr = clamp(self.player[0] + dr, 0, self.size - 1)
        nc = clamp(self.player[1] + dc, 0, self.size - 1)
        next_position = (nr, nc)

        if next_position in self.obstacles:
            return

        self.player = next_position

    def step(self, direction: str) -> Tuple[bool, str]:
        self.move_player(direction)
        self.moves_taken += 1
        self.echo_trail.record(self.player)

        if self.echo_trail.collides_with(self.player):
            return True, "Your own echo caught you!"  # Loss

        if self.player == self.goal:
            return True, "You reached the goal before your echo!"  # Win

        if self.moves_taken >= self.max_moves:
            return True, "You ran out of moves and faded into the maze."  # Draw

        return False, ""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A time-echo maze where your past steps chase you."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=int(os.environ.get("ECHO_MAZE_SEED", 42)),
        help="Seed for deterministic mazes (default: 42 or ECHO_MAZE_SEED).",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=7,
        help="Maze width/height (default: 7).",
    )
    parser.add_argument(
        "--obstacles",
        type=int,
        default=7,
        help="Number of obstacles in the maze (default: 7).",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=2,
        help="Turns before your echo mimics your steps (default: 2).",
    )
    parser.add_argument(
        "--max-moves",
        type=int,
        default=40,
        help="Maximum turns allowed before fading away (default: 40).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    game = EchoMaze(
        size=args.size,
        obstacle_count=args.obstacles,
        seed=args.seed,
        echo_trail=EchoTrail(delay=args.delay),
        max_moves=args.max_moves,
    )

    intro = textwrap.dedent(
        """
        Echo Maze
        ---------
        In this mini-game, every move you make leaves a time echo. After a short delay
        that echo walks your exact path. If it touches you, you lose. If you reach the
        goal first, you win. Obstacles (#) are immovable, and the echo ignores them
        because it only visits your previous steps.
        """
    ).strip()
    print(intro)
    print()

    while True:
        print(game.display())
        command = input("> ").strip().lower()

        if not command:
            continue

        if command[0] == "q":
            print("You left the maze before meeting your echo. Goodbye!")
            return

        if command[0] not in {"w", "a", "s", "d"}:
            print("Please use W/A/S/D to move or Q to quit.")
            continue

        finished, message = game.step(command[0])
        if finished:
            print(game.display())
            print(message)
            return


if __name__ == "__main__":
    main()
