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
import RPi.GPIO as GPIO

serial = spi(port=0, device=0)
led_matrix = max7219(serial, height=48, width=8, block_orientation=180)
buzzer_pin = 16
GPIO.setmode(GPIO.BCM)
GPIO.setup(buzzer_pin, GPIO.OUT)

buzzer = GPIO.PWM(buzzer_pin, 440)

spi_result = spidev.SpiDev()
spi_result.open(0, 1)
spi_result.max_speed_hz = 500000

# Game state variables
pong = np.zeros((16, 24), dtype=np.uint8)
left_score = 0
right_score = 0
ball_pos = {"x": 12, "y": 8}
ball_dir = {"x": 1, "y": 1}  # Ball direction: 1 for down/right, -1 for up/left

paddle_speed_level = {0: 0, 1: 200, 2: 350, 3: 500}  # three speed levels
paddle_speed = [0, 0]
left_paddle_pos = 7000
right_paddle_pos = 7000
start = False

players_ready = [False, False]


def play_tone(frequency, duration):
    buzzer.ChangeFrequency(frequency)
    buzzer.start(50)  # 50% duty cycle
    time.sleep(duration)
    buzzer.stop()


def play_hit_tone():
    play_tone(200, 0.1)  # 1000 Hz for 0.1 seconds


def play_winning_tone():
    melody = [(500, 0.2), (600, 0.2), (700, 0.2), (800, 0.4)]
    for freq, dur in melody:
        play_tone(freq, dur)
        time.sleep(0.05)


class JoystickReceiver:
    def __init__(self, port=5000):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", port))
        print(f"Listening on UDP port {port}")

    def receive_data(self):
        while True:
            try:
                data, addr = self.sock.recvfrom(1024)
                controller_id, y, switch_changed = struct.unpack("iii", data)
                self.handle_joystick(controller_id, y, switch_changed)

            except Exception as e:
                print(f"Error receiving data: {e}")

    def handle_joystick(self, controller_id, y, switch_changed):
        global left_paddle_pos, right_paddle_pos
        # print("ID", controller_id, "value", y, "switch_state", switch_state)
        abs_value = abs(y)
        if abs_value in paddle_speed_level.keys():
            paddle_speed[controller_id] = (
                paddle_speed_level[abs_value]
                if y >= 0
                else paddle_speed_level[abs_value] * -1
            )

        if switch_changed:
            players_ready[controller_id] = not players_ready[controller_id]
            is_ready = "ready" if players_ready[controller_id] else "not ready"
            print(f"Player {controller_id} is {is_ready}!")


def clear_screen():
    global pong
    pong.fill(0)


def update_paddles(left_paddle_pos, right_paddle_pos):
    left_paddle_pos = int(left_paddle_pos / 1000)
    right_paddle_pos = int(right_paddle_pos / 1000)
    pong[:, 0] = 0  # Clear left paddle column
    pong[:, 23] = 0  # Clear right paddle column

    for offset in range(-1, 2):
        if 0 <= left_paddle_pos + offset < 16:
            pong[left_paddle_pos + offset, 0] = 1
        if 0 <= right_paddle_pos + offset < 16:
            pong[right_paddle_pos + offset, 23] = 1


def move_ball():
    global ball_pos, ball_dir, left_score, right_score

    # check before moving
    next_x = ball_pos["x"] + ball_dir["x"]

    # Left paddle collision
    if next_x < 1 and ball_dir["x"] < 0:
        if (
            (0 <= ball_pos["y"] < 16 and pong[ball_pos["y"], 0] == 1)
            or (0 <= ball_pos["y"] + 1 < 16 and pong[ball_pos["y"] + 1, 0] == 1)
            or (0 <= ball_pos["y"] - 1 < 16 and pong[ball_pos["y"] - 1, 0] == 1)
        ):
            ball_dir["x"] *= -1
            play_hit_tone()
            return

    # Right paddle collision
    if next_x > 22 and ball_dir["x"] > 0:
        if (
            (0 <= ball_pos["y"] < 16 and pong[ball_pos["y"], 23] == 1)
            or (0 <= ball_pos["y"] + 1 < 16 and pong[ball_pos["y"] + 1, 23] == 1)
            or (0 <= ball_pos["y"] - 1 < 16 and pong[ball_pos["y"] - 1, 23] == 1)
        ):
            ball_dir["x"] *= -1
            play_hit_tone()
            return

    # update if no collision
    ball_pos["x"] += ball_dir["x"]
    ball_pos["y"] += ball_dir["y"]

    # wall collisions
    if ball_pos["y"] <= 0 or ball_pos["y"] >= 15:
        ball_dir["y"] *= -1

    # Scoring
    if ball_pos["x"] < 0:
        right_score += 1
        print(f"Left: {left_score} | Right: {right_score}")
        display_score(left_score, right_score)
        play_winning_tone()
        reset_game()
    elif ball_pos["x"] >= 24:
        left_score += 1
        print(f"Left: {left_score} | Right: {right_score}")
        display_score(left_score, right_score)
        play_winning_tone()
        reset_game()


def reset_game():
    """Reset the game after a score."""
    global ball_pos, ball_dir, left_score, right_score, players_ready, start

    if left_score >= 4 or right_score >= 4:
        print(f"Game Over! Winner: {'Left' if left_score >= 4 else 'Right'}")

        start = False
        left_score = 0
        right_score = 0
        players_ready = [False, False]
        update_paddles(7000, 7000)
        display_score(left_score, right_score)

    ball_pos = {"x": 12, "y": 8}
    ball_dir = {"x": random.choice([-1, 1]), "y": random.choice([-1, 1])}
    clear_screen()


def set_bits_for_score(score):
    return (0b1111 << (4 - score)) & 0b1111


def circular_shift_left(value, bits=8):
    return ((value << 1) | (value >> (bits - 1))) & ((1 << bits) - 1)


def render_led_matrix():
    global pong

    with canvas(led_matrix) as draw:
        for x, row in enumerate(np.hstack((pong[:8, :], pong[8:, :]))):
            for y in range(len(row)):
                if row[y]:
                    draw.point((x, y), fill="white")


def reverse_4_bits(n):
    return (
        ((n & 0b0001) << 3)
        | ((n & 0b0010) << 1)
        | ((n & 0b0100) >> 1)
        | ((n & 0b1000) >> 3)
    )


def display_score(left_score, right_score):
    first_player_bits = set_bits_for_score(left_score)
    second_player_bits = set_bits_for_score(right_score)
    combined_score = circular_shift_left(
        (first_player_bits << 4) | reverse_4_bits(second_player_bits)
    )
    spi_result.xfer2([combined_score])


def cleanup_spi():
    spi_result.close()


def cleanup_gpio():
    GPIO.cleanup()


atexit.register(cleanup_spi)


def update_game_state():
    global left_paddle_pos, right_paddle_pos

    left_paddle_pos += paddle_speed[0]
    right_paddle_pos += paddle_speed[1]

    left_paddle_pos = max(1000, min(left_paddle_pos, 14000))
    right_paddle_pos = max(1000, min(right_paddle_pos, 14000))

    update_paddles(left_paddle_pos, right_paddle_pos)


# Main game loop
def main():
    global pong, start
    receiver = JoystickReceiver()
    controller_monitor = threading.Thread(target=receiver.receive_data)
    controller_monitor.start()
    framerate = 60
    frame_time = 1 / framerate
    game_started = False

    ball_speed = 0.1
    last_ball_update = time.time()
    display_score(0, 0)

    while not game_started:
        print("Waiting for both players to be ready")
        display_score(4 if players_ready[0] else 0, 4 if players_ready[1] else 0)
        time.sleep(0.5)
        if start:
            game_started = True
            play_tone(500, 0.2)
            time.sleep(1)
            play_tone(700, 0.2)
            time.sleep(1)
            play_tone(1000, 0.2)

        if all(players_ready):
            start = True

    while True:
        start_time = time.time()
        update_game_state()

        while not start:
            time.sleep(0.5)
            if all(players_ready):
                start = True
            if start:
                game_started = True
                play_tone(700, 0.2)
                time.sleep(0.5)
                play_tone(900, 0.2)
                time.sleep(0.5)
                play_tone(1200, 0.2)

        current_time = time.time()
        if current_time - last_ball_update >= ball_speed:
            move_ball()
            last_ball_update = current_time

        pong[ball_pos["y"]][ball_pos["x"]] = 1
        render_led_matrix()
        pong[ball_pos["y"]][ball_pos["x"]] = 0

        elapsed_time = time.time() - start_time
        time.sleep(max(0, frame_time - elapsed_time))


if __name__ == "__main__":
    main()
    cleanup_gpio()
    cleanup_spi()
