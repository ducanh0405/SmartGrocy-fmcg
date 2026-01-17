import asyncio
import logging
import nats
from nats.errors import ConnectionClosedError, TimeoutError, NoServersError
from typing import Optional

# Configure "Beast Mode" Logging
logger = logging.getLogger("datastorm.broker")

class NatsBroker:
    """
    The 'Air-Gapped' Publisher.
    
    Architecture:
    - Singleton pattern (mostly).
    - Asynchronous / Non-blocking.
    - "Fire and Forget": If NATS is down, we DROP the message. 
      We do NOT crash. We do NOT wait. 
      The Engine's physics must go on.
    """

    def __init__(self, nats_url: str = "nats://localhost:4222"):
        self.nats_url = nats_url
        self.nc: Optional[nats.aio.client.Client] = None
        self._connected = False

    async def connect(self):
        """
        Connects to NATS. 
        Does NOT block indefinitely. logical timeout included.
        """
        try:
            self.nc = nats.Client()
            # "Unbreakable" Options:
            # - connect_timeout: Fail fast (2s)
            # - max_reconnect_attempts: Keep trying in background, but don't block main loop startup forever if strictly async, 
            #   but here we await connect. So we set a small timeout.
            await self.nc.connect(
                servers=[self.nats_url],
                connect_timeout=2,
                reconnect_time_wait=2,
                max_reconnect_attempts=-1, # Retry forever in background
                name="python-core-publisher"
            )
            self._connected = True
            logger.info(f"✅ NATS Connected to {self.nats_url}")
        except (NoServersError, TimeoutError) as e:
            logger.error(f"⚠️ NATS Connection Failed: {e}. Running in 'Offline Mode' (Dropping packets).")
            self._connected = False
        except Exception as e:
            logger.critical(f"❌ NATS Critical Error: {e}")
            self._connected = False

    async def publish(self, subject: str, payload: bytes):
        """
        The 'Fire and Forget' method.
        
        Args:
            subject: The topic (e.g. 'dashboard.updates')
            payload: Protobuf binary bytes
        """
        if not self._connected or not self.nc:
            # Drop packet silently/debug log to preserve Engine CPU cycles
            # logger.debug(f"Packet dropped (No NATS): {subject}") 
            return

        try:
            # publish() in nats-py is async but fast (just writes to buffer).
            # We treat it as fire-and-forget.
            await self.nc.publish(subject, payload)
        except Exception as e:
            # If buffer is full or connection flakey, log and move on.
            # NEVER raise exception to the Orchestrator.
            logger.warning(f"⚠️ Publish Failed: {e}")

    async def close(self):
        if self.nc:
            await self.nc.close()
            logger.info("NATS Connection Closed.")

# Global Singleton Instance
broker = NatsBroker()
