from datetime import datetime


def get_localzone():
    return datetime.now().astimezone().tzinfo
