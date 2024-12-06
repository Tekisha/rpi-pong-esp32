import socket


devices = [
    socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM),
    socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM),
]
adapter = "CC:5E:F8:2D:69:92"


def init_connection(device_address, controller_number, channel):
    devices[controller_number - 1].bind((adapter, channel))
    devices[controller_number - 1].connect((device_address, 1))


def read_value(controller_number):
    value = int.from_bytes(devices[controller_number - 1].recv(32), signed=True)
    return value


def close_connections():
    devices[0].close()
    devices[1].close()


if __name__ == "__main__":
    init_connection("A0:B7:65:2D:30:5A", 1, 3)
    while True:
        read_value(1)
