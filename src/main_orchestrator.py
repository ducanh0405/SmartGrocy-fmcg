import asyncio
import logging
import random
import time
import os
import sys

# Add the project root to sys.path to ensure absolute imports work
sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from src.core.broker import broker  # The new Air-Gapped Broker

# Configure Beast Mode Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("datastorm.orchestrator")


async def main():
    """
    Main Orchestrator - The Heart of the System.
    """
    logger.info("🚀 DataStorm Engine v2.0 Starting...")

    # 1. Connect to Infrastructure (Non-blocking / Fault Tolerant)
    await broker.connect()

    # 2. Main Physics Loop
    try:
        tick_count = 0
        while True:
            # --- A. Simulate Heavy HFT Logic ---
            # In reality, this would be complex inventory optimization / price calc
            price = 100 + (random.random() * 10)
            volume = random.randint(1, 1000)

            # --- B. Fire-and-Forget Publish (Protobuf payload simulation) ---
            # Create the MarketTick
            tick = dashboard_pb2.MarketTick(
                symbol="BTC-USD",
                price=price,
                volume=float(volume),
                timestamp=int(time.time() * 1000),
                momentum=random.random(),  # Placeholder logic
            )

            # Wrap in the Envelope
            event = dashboard_pb2.DashboardEvent(market_tick=tick)

            # Serialize to binary
            payload = event.SerializeToString()

            # Critical: This does NOT wait for network ack.
            await broker.publish("dashboard.updates", payload)

            # --- C. Loop Control (50Hz target for now) ---
            tick_count += 1
            if tick_count % 100 == 0:
                logger.info(
                    f"⚡ Engine Heartbeat: {tick_count} ticks processed. Latest: {price:.2f}"
                )

            # Precise sleep to maintain loop rate (simple version)
            await asyncio.sleep(0.02)  # 50ms = 20Hz approx

    except KeyboardInterrupt:
        logger.info("🛑 Stopping Engine...")
    finally:
        await broker.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
