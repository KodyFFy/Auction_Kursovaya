from typing import Optional
from aiokafka import AIOKafkaProducer

from app.core.config import settings

_producer: Optional[AIOKafkaProducer] = None


async def get_producer() -> Optional[AIOKafkaProducer]:
    global _producer
    if not settings.enable_kafka:
        return None
    if _producer is None:
        _producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            client_id=settings.kafka_client_id,
        )
        await _producer.start()
    return _producer


async def stop_producer() -> None:
    global _producer
    if _producer is not None:
        await _producer.stop()
        _producer = None
