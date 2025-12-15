import argparse
import os
import random
import textwrap
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import messagebox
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


class EchoMazeApp:
    """Tkinter-based visual runner for the Echo Maze game."""

    cell_size: int = 72
    padding: int = 12

    def __init__(self, root: tk.Tk, args: argparse.Namespace):
        self.root = root
        self.root.title("Echo Maze: Race Your Time Echo")

        self.args = args
        self.rng = random.Random(args.seed)
        self.game = self._create_game()

        self.info_var = tk.StringVar()
        self.tip_var = tk.StringVar(value="Use WASD or arrow keys to move")

        self._build_ui()
        self._bind_keys()
        self._refresh()

    def _create_game(self) -> EchoMaze:
        return EchoMaze(
            size=self.args.size,
            obstacle_count=self.args.obstacles,
            seed=self.rng.randint(0, 9999),
            echo_trail=EchoTrail(delay=self.args.delay),
            max_moves=self.args.max_moves,
        )

    def _build_ui(self) -> None:
        frame = tk.Frame(self.root, padx=self.padding, pady=self.padding)
        frame.pack()

        canvas_size = self.cell_size * self.game.size
        self.canvas = tk.Canvas(
            frame,
            width=canvas_size,
            height=canvas_size,
            bg="#0c1021",
            highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, columnspan=3)

        self.info_label = tk.Label(frame, textvariable=self.info_var, anchor="w")
        self.info_label.grid(row=1, column=0, sticky="w", pady=(8, 0))

        self.tip_label = tk.Label(
            frame, textvariable=self.tip_var, fg="#6aa9ff", anchor="w"
        )
        self.tip_label.grid(row=2, column=0, sticky="w")

        self.restart_button = tk.Button(
            frame,
            text="New Maze",
            command=self.reset_game,
            bg="#1e2638",
            fg="white",
            padx=14,
            pady=6,
            relief=tk.FLAT,
        )
        self.restart_button.grid(row=1, column=2, rowspan=2, sticky="e")

    def _bind_keys(self) -> None:
        for key in ("w", "a", "s", "d", "<Up>", "<Left>", "<Down>", "<Right>"):
            self.root.bind(key, self.on_key)

    def reset_game(self) -> None:
        self.game = self._create_game()
        self.tip_var.set("Use WASD or arrow keys to move")
        self._refresh()

    def on_key(self, event: tk.Event) -> None:
        mapping = {
            "w": "w",
            "a": "a",
            "s": "s",
            "d": "d",
            "Up": "w",
            "Left": "a",
            "Down": "s",
            "Right": "d",
        }
        key = event.keysym.lower()
        direction = mapping.get(key)
        if direction is None:
            return

        finished, message = self.game.step(direction)
        self._refresh()

        if finished:
            self.tip_var.set(message)
            messagebox.showinfo("Game Over", message)

    def _refresh(self) -> None:
        self.canvas.delete("all")
        for r in range(self.game.size):
            for c in range(self.game.size):
                self._draw_cell(r, c)

        self.info_var.set(
            f"Moves: {self.game.moves_taken}/{self.game.max_moves}  |  "
            f"Echo delay: {self.game.echo_trail.delay}  |  Seed: {self.game.seed}"
        )

    def _draw_cell(self, row: int, col: int) -> None:
        x0 = col * self.cell_size
        y0 = row * self.cell_size
        x1 = x0 + self.cell_size
        y1 = y0 + self.cell_size

        cell = (row, col)
        fill, outline, text, color = self._cell_style(cell)
        self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=2)
        if text:
            self.canvas.create_text(
                (x0 + x1) / 2,
                (y0 + y1) / 2,
                text=text,
                fill=color,
                font=("Helvetica", int(self.cell_size * 0.28), "bold"),
            )

    def _cell_style(self, cell: Coordinate) -> Tuple[str, str, str, str]:
        if cell == self.game.player:
            return "#1e88e5", "#8cc6ff", "P", "white"
        if cell == self.game.goal:
            return "#2e7d32", "#8bc34a", "G", "#f1ffe7"
        if cell == self.game.echo_trail.echo_position:
            return "#ff8a65", "#ffd7c2", "E", "#0c0c0c"
        if cell in self.game.obstacles:
            return "#2c303b", "#4b5164", "", ""
        return "#111525", "#1f2433", "", ""


def main() -> None:
    args = parse_args()
    intro = textwrap.dedent(
        """
        Echo Maze (Visual Edition)
        --------------------------
        Outmaneuver your own time echo inside a neon grid. Use WASD or your arrow keys
        to race toward the goal before the delayed echo of your path collides with you.
        Obstacles are impassable, but the echo ignores them because it only follows the
        trail you already laid down.
        """
    ).strip()

    print(intro)
    print("Launching window... close it or press Ctrl+C to exit.")

    root = tk.Tk()
    EchoMazeApp(root, args)
    root.mainloop()


if __name__ == "__main__":
    main()
