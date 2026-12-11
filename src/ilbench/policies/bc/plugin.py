from ..base import PolicyPlugin
from .runtime import load_runtime
from .trainer import train


class Plugin(PolicyPlugin):
    def train(self, c):
        train(c)

    def runtime(self, c):
        return load_runtime(c)
