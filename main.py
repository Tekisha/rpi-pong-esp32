# from luma.emulator.device import pygame
from luma.core.render import canvas
import random
import threading
import socket
import struct
import atexit
import time
from luma.led_matrix.device import max7219
from luma.core.interface.serial import spi
import spidev
import numpy as np

serial = spi(port = 0, device = 0)
led_matrix = max7219(serial, height=48, width=8, block_orientation = 180)

spi_result = spidev.SpiDev()
spi_result.open(0, 1)
spi_result.max_speed_hz = 500000

# device = pygame(
#     width=24 * 10, height=16 * 10, transform="scale2x", scale=2, frame_rate=30
# )  # 3x2 LED matrices (each 8x8)

# Game state variables
pong = [[0b00000000 for _ in range(16)] for _ in range(3)]
left_score = 0
right_score = 0
ball_pos = {"x": 12, "y": 8}
ball_dir = {"x": 1, "y": 1}  # Ball direction: 1 for down/right, -1 for up/left

paddle_speed_level = {0: 0, 1: 300, 2: 600, 3: 1200}  # three speed levels
paddle_speed = [0, 0]

players_ready = [True, True]


class JoystickReceiver:
    def __init__(self, port=5000):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", port))
        print(f"Listening on UDP port {port}")

    def receive_data(self):
        while True:
            try:
                data, addr = self.sock.recvfrom(1024)
                controller_id, y, switch_state = struct.unpack("iii", data)
                self.handle_joystick(controller_id, y, switch_state)

            except Exception as e:
                print(f"Error receiving data: {e}")

    def handle_joystick(self, controller_id, y, switch_state):
        #print("ID", controller_id, "value", y, "switch_state", switch_state)
        abs_value = abs(y)
        if abs_value in paddle_speed_level.keys():
            paddle_speed[controller_id] = (
                paddle_speed_level[abs_value]
                if y >= 0
                else paddle_speed_level[abs_value] * -1
            )
        
        if switch_state == 0:
            players_ready[controller_id] = True
            print(f"Player {controller_id} is ready!")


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
        print(f"Left: {left_score} | Right: {right_score}")
        send_to_shift_register()
        time.sleep(2)
        reset_game()
    elif ball_pos["x"] >= 24:
        left_score += 1
        print(f"Left: {left_score} | Right: {right_score}")
        send_to_shift_register()
        time.sleep(2)
        reset_game()


def reset_game():
    """Reset the game after a score."""
    global ball_pos, ball_dir, left_score, right_score

    if left_score >= 4 or right_score >= 4:
        print(f"Game Over! Winner: {'Left' if left_score >= 4 else 'Right'}")

        left_score = 0
        right_score = 0

        send_to_shift_register((left_score << 4) | right_score)

    ball_pos = {"x": 12, "y": 8}
    ball_dir = {"x": random.choice([-1, 1]), "y": random.choice([-1, 1])}
    clear_screen()

def set_bits_for_score(score):
    return (0b1111 << (4-score)) & 0b1111

def circular_shift_left(value, bits=8):
    return ((value << 1) | (value >> (bits - 1))) & ((1 << bits) - 1)


# def render_display():
#     """Render the current game state to the Pygame emulator."""
#     with canvas(device) as draw:
#         # Draw paddles and ball
#         draw.rectangle(
#             (
#                 ball_pos["x"] * 10,
#                 ball_pos["y"] * 10,
#                 ball_pos["x"] * 10 + 10,
#                 ball_pos["y"] * 10 + 10,
#             ),
#             fill="red",
#         )
#         for matrix_index, column_data in enumerate(pong):
#             for row_index, row_value in enumerate(column_data):
#                 for bit_position in range(8):
#                     if row_value & (1 << (7 - bit_position)):  # Check each bit
#                         x = matrix_index * 8 + bit_position
#                         y = row_index
#                         draw.rectangle(
#                             (x * 10, y * 10, x * 10 + 10, y * 10 + 10), fill="white"
#                         )

def transpose_matrix():
    global pong
    
    pong_np = np.array(pong, dtype=np.uint8)

    combined = pong_np.reshape(-1, 8)

    return combined.T

def render_led_matrix(matrix):
    with canvas(led_matrix) as draw:
        for y, row in enumerate(matrix):
            for x in range(48):
                if row & (1 << (7 - x % 8)):
                    draw.point((x,y), fill = "white")

def invert_bits(bits):
    return ~bits & 0b1111

def send_to_shift_register():
    global left_score, right_score
    first_player_bits = invert_bits(set_bits_for_score(left_score))
    second_player_bits = set_bits_for_score(right_score)
    combined_score = circular_shift_left((first_player_bits << 4) | second_player_bits)
    spi_result.xfer2([combined_score])

def cleanup_spi():
    spi_result.close()

atexit.register(cleanup_spi)

# Main game loop
def main():
    global pong
    left_paddle_pos = 6000
    right_paddle_pos = 1000
    receiver = JoystickReceiver()
    controller_monitor = threading.Thread(target=receiver.receive_data)
    controller_monitor.start()
    ball_speed = 2

    while not all(players_ready):
        print("Waiting for both players to be ready")
        time.sleep(0.5)
        

    while True:
        left_paddle_pos += paddle_speed[0]
        if left_paddle_pos < 1000:
            left_paddle_pos = 1000
        if left_paddle_pos > 14000:
            left_paddle_pos = 14000

        right_paddle_pos += paddle_speed[1]
        if right_paddle_pos < 1000:
            right_paddle_pos = 1000
        if right_paddle_pos > 14000:
            right_paddle_pos = 14000

        update_paddles(left_paddle_pos, right_paddle_pos)

        if not ball_speed:
            move_ball()
            ball_speed = 2
        else:
            ball_speed -= 1

        render_led_matrix(transpose_matrix())
        #print(left_paddle_pos)
        # time.sleep(0.1)


if __name__ == "__main__":
    main()
