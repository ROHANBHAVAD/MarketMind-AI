import asyncio
import logging

log = logging.getLogger("marketmind.websocket")


class LiveWebSocketClient:
    def __init__(self, reconnect_delay: float = 5.0):
        self.reconnect_delay = reconnect_delay
        self.running = False

    async def run(self):
        self.running = True
        log.warning("Live WebSocket integration requires provider-specific token and feed configuration")
        while self.running:
            await asyncio.sleep(self.reconnect_delay)

    def stop(self):
        self.running = False
