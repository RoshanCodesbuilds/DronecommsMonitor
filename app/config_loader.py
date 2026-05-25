import json
import os
import sys


def resource_path(relative_path):

    try:
        base_path = sys._MEIPASS

    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def load_config():

    config_path = resource_path("config/config.json")

    with open(config_path, "r") as file:

        config = json.load(file)

    return config