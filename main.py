from abc import abstractmethod
from luma.emulator.device import pygame
from luma.core.render import canvas
import time
import random
import threading

from bt import init_connection, read_value

# Initialize the Pygame emulator
device = pygame(
    width=24 * 10, height=16 * 10, transform="scale2x", scale=2, frame_rate=30
)  # 3x2 LED matrices (each 8x8)

# Game state variables
pong = [
    [0b00000000 for _ in range(16)] for _ in range(3)
]  # Representing 3 horizontal matrices
left_score = 0
right_score = 0
ball_pos = {"x": 12, "y": 8}
ball_dir = {"x": 1, "y": 1}  # Ball direction: 1 for down/right, -1 for up/left

paddle_speed_modes = {0: 0, 1: 100, 2: 500, 3: 1000, 4: 2000, 5: 3000}

paddle_speed = [0, 0]


# Helper functions
def clear_screen():
    global pong
    pong = [[0b00000000 for _ in range(16)] for _ in range(3)]


def update_paddles(left_paddle_pos, right_paddle_pos):
    left_paddle_pos = int(left_paddle_pos / 1000)
    right_paddle_pos = int(right_paddle_pos / 1000)
    """Update paddle positions."""
    for col in range(16):
        pong[0][col] = 0b00000000  # Clear left paddle column
        pong[2][col] = 0b00000000  # Clear right paddle column

    for offset in range(left_paddle_pos - 1, left_paddle_pos + 2):
        if 0 < left_paddle_pos < 15:
            pong[0][offset] = 0b10000000

    for offset in range(right_paddle_pos - 1, right_paddle_pos + 2):
        if 0 < right_paddle_pos < 15:
            pong[2][offset] = 0b00000001


def move_ball():
    """Move the ball and handle collisions."""
    global ball_pos, ball_dir, left_score, right_score

    # Update position
    ball_pos["x"] += ball_dir["x"]
    ball_pos["y"] += ball_dir["y"]

    # Wall collisions
    if ball_pos["y"] < 0 or ball_pos["y"] >= 16:
        ball_dir["y"] *= -1  # Reverse direction

    # Paddle collisions
    if ball_pos["x"] == 0 and pong[0][ball_pos["y"]] == 0b10000000:
        ball_dir["x"] *= -1
    elif ball_pos["x"] == 23 and pong[2][ball_pos["y"]] == 0b00000001:
        ball_dir["x"] *= -1

    # Scoring
    if ball_pos["x"] < 0:
        right_score += 1
        reset_game()
    elif ball_pos["x"] >= 24:
        left_score += 1
        reset_game()


def reset_game():
    """Reset the game after a score."""
    global ball_pos, ball_dir
    ball_pos = {"x": 12, "y": 8}
    ball_dir = {"x": random.choice([-1, 1]), "y": random.choice([-1, 1])}
    clear_screen()


def render_display():
    """Render the current game state to the Pygame emulator."""
    with canvas(device) as draw:
        # Draw paddles and ball
        draw.rectangle(
            (
                ball_pos["x"] * 10,
                ball_pos["y"] * 10,
                ball_pos["x"] * 10 + 10,
                ball_pos["y"] * 10 + 10,
            ),
            fill="red",
        )
        for matrix_index, column_data in enumerate(pong):
            for row_index, row_value in enumerate(column_data):
                for bit_position in range(8):
                    if row_value & (1 << (7 - bit_position)):  # Check each bit
                        x = matrix_index * 8 + bit_position
                        y = row_index
                        draw.rectangle(
                            (x * 10, y * 10, x * 10 + 10, y * 10 + 10), fill="white"
                        )


def update_paddle_speed(controller_number):
    while True:
        value = read_value(controller_number)
        abs_value = abs(value)
        if abs_value in paddle_speed_modes.keys():
            paddle_speed[controller_number - 1] = (
                paddle_speed_modes[abs_value]
                if value >= 0
                else paddle_speed_modes[abs_value] * -1
            )


# Main game loop
def main():
    global pong
    init_connection("A0:B7:65:2D:30:5A", 1, 3)
    left_paddle_pos = 6000
    right_paddle_pos = 1000
    left_controller = threading.Thread(target=update_paddle_speed, args=(1,))
    left_controller.start()

    while True:
        # Simulate paddle input (can be replaced with actual input logic)
        # left_paddle_pos = max(0, min(13, left_paddle_pos + random.choice([-1, 1])))
        # right_paddle_pos = max(0, min(13, right_paddle_pos + random.choice([-1, 1])))

        # right_paddle_pos += 3000
        left_paddle_pos += paddle_speed[0]
        if left_paddle_pos < 1000:
            left_paddle_pos = 1000

        if left_paddle_pos > 14000:
            left_paddle_pos = 14000

        update_paddles(left_paddle_pos, right_paddle_pos)
        # move_ball()
        render_display()
        print(left_paddle_pos)
        # time.sleep(0.01)


if __name__ == "__main__":
    main()
