"""
KrishiSahayak Kafka Messaging Layer
====================================
Per conference paper Section 3.1 & 3.6:
- Apache Kafka for fault-tolerant communication
- Zero message loss during connectivity outages
- Typed Kafka topics for prediction and advisory requests
- Replication factor 3, ISR=2, acks=all
- SQLite local queue for offline client persistence

This module provides:
1. KafkaProducer wrapper for publishing prediction/chat events
2. KafkaConsumer wrapper for processing events
3. SQLite-based local queue for offline resilience
4. Graceful fallback to direct processing when Kafka is unavailable
"""

import os
import json
import time
import sqlite3
import asyncio
import logging
from pathlib import Path
from typing import Dict, Optional, Callable, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# Kafka topic names
TOPICS = {
    "prediction_request": "krishisahayak.prediction.request",
    "prediction_result": "krishisahayak.prediction.result",
    "chat_request": "krishisahayak.chat.request",
    "chat_result": "krishisahayak.chat.result",
    "advisory": "krishisahayak.advisory",
    "ocr_request": "krishisahayak.ocr.request",
}

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")


class LocalMessageQueue:
    """
    SQLite-based local queue for message persistence during Kafka/network outages.
    Per conference paper: "client devices persist advisory requests in a local SQLite
    queue for broker replay"
    """

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = str(Path(__file__).parent.parent.parent / "data" / "message_queue.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self._db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                key TEXT,
                payload TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                retry_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS message_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                key TEXT,
                payload_summary TEXT,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                delivered_at TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()

    def enqueue(self, topic: str, payload: Dict, key: str = None):
        """Add message to local queue for later delivery."""
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO pending_messages (topic, key, payload) VALUES (?, ?, ?)",
            (topic, key, json.dumps(payload))
        )
        conn.commit()
        conn.close()
        logger.debug(f"Message queued locally: {topic}")

    def get_pending(self, limit: int = 100):
        """Get pending messages for replay to Kafka."""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute(
            "SELECT id, topic, key, payload FROM pending_messages WHERE status='pending' ORDER BY id LIMIT ?",
            (limit,)
        )
        messages = cursor.fetchall()
        conn.close()
        return [{"id": m[0], "topic": m[1], "key": m[2], "payload": json.loads(m[3])} for m in messages]

    def mark_delivered(self, msg_id: int):
        """Mark message as delivered to Kafka."""
        conn = sqlite3.connect(self._db_path)
        conn.execute("UPDATE pending_messages SET status='delivered' WHERE id=?", (msg_id,))
        conn.commit()
        conn.close()

    def log_message(self, topic: str, key: str, payload_summary: str, status: str):
        """Log message for audit trail."""
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO message_log (topic, key, payload_summary, status, delivered_at) VALUES (?, ?, ?, ?, ?)",
            (topic, key, payload_summary, status, datetime.utcnow().isoformat() if status == "delivered" else None)
        )
        conn.commit()
        conn.close()

    def get_stats(self) -> Dict:
        """Get queue statistics."""
        conn = sqlite3.connect(self._db_path)
        pending = conn.execute("SELECT COUNT(*) FROM pending_messages WHERE status='pending'").fetchone()[0]
        delivered = conn.execute("SELECT COUNT(*) FROM pending_messages WHERE status='delivered'").fetchone()[0]
        total_logged = conn.execute("SELECT COUNT(*) FROM message_log").fetchone()[0]
        conn.close()
        return {"pending": pending, "delivered": delivered, "total_logged": total_logged}


class KrishiKafkaProducer:
    """
    Kafka producer with automatic fallback to local SQLite queue.
    Per conference paper: replication factor 3, ISR=2, acks=all.
    """

    def __init__(self):
        self._producer = None
        self._kafka_available = False
        self._local_queue = LocalMessageQueue()
        self._message_count = 0
        self._failed_count = 0

    async def start(self):
        """Initialize Kafka producer connection."""
        try:
            from aiokafka import AIOKafkaProducer
            self._producer = AIOKafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                acks="all",  # Wait for all replicas (paper: acks=all)
                retry_backoff_ms=100,
                request_timeout_ms=30000,
            )
            await self._producer.start()
            self._kafka_available = True
            logger.info(f"Kafka producer connected to {KAFKA_BOOTSTRAP}")

            # Replay any queued messages
            await self._replay_queued()

        except Exception as e:
            logger.warning(f"Kafka unavailable ({e}). Using local queue fallback.")
            self._kafka_available = False

    async def stop(self):
        if self._producer:
            await self._producer.stop()

    async def send(self, topic: str, payload: Dict, key: str = None):
        """Send message to Kafka or queue locally if unavailable."""
        self._message_count += 1

        if self._kafka_available and self._producer:
            try:
                await self._producer.send_and_wait(topic, value=payload, key=key)
                self._local_queue.log_message(topic, key, str(payload)[:200], "delivered")
                return True
            except Exception as e:
                logger.warning(f"Kafka send failed: {e}. Queuing locally.")
                self._kafka_available = False
                self._failed_count += 1

        # Fallback: queue locally
        self._local_queue.enqueue(topic, payload, key)
        self._local_queue.log_message(topic, key, str(payload)[:200], "queued")
        return False

    async def _replay_queued(self):
        """Replay locally queued messages to Kafka."""
        pending = self._local_queue.get_pending()
        if not pending:
            return
        logger.info(f"Replaying {len(pending)} queued messages to Kafka...")
        for msg in pending:
            try:
                await self._producer.send_and_wait(msg["topic"], value=msg["payload"], key=msg["key"])
                self._local_queue.mark_delivered(msg["id"])
            except Exception:
                break  # Stop replay on first failure

    def get_stats(self) -> Dict:
        queue_stats = self._local_queue.get_stats()
        return {
            "kafka_available": self._kafka_available,
            "bootstrap_servers": KAFKA_BOOTSTRAP,
            "total_messages": self._message_count,
            "failed_messages": self._failed_count,
            "local_queue": queue_stats,
        }


class KrishiKafkaConsumer:
    """
    Kafka consumer for processing prediction/chat events.
    Per conference paper: 500ms offset commit interval.
    """

    def __init__(self, topics: list, group_id: str = "krishisahayak-ml"):
        self._topics = topics
        self._group_id = group_id
        self._consumer = None
        self._handlers: Dict[str, Callable] = {}

    def register_handler(self, topic: str, handler: Callable):
        """Register a message handler for a topic."""
        self._handlers[topic] = handler

    async def start(self):
        """Start consuming messages."""
        try:
            from aiokafka import AIOKafkaConsumer
            self._consumer = AIOKafkaConsumer(
                *self._topics,
                bootstrap_servers=KAFKA_BOOTSTRAP,
                group_id=self._group_id,
                value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                auto_offset_reset="earliest",
                enable_auto_commit=True,
                auto_commit_interval_ms=500,  # Paper: 500ms offset commit interval
            )
            await self._consumer.start()
            logger.info(f"Kafka consumer started for topics: {self._topics}")

            async for msg in self._consumer:
                handler = self._handlers.get(msg.topic)
                if handler:
                    try:
                        await handler(msg.value)
                    except Exception as e:
                        logger.error(f"Handler error for {msg.topic}: {e}")
        except ImportError:
            logger.warning("aiokafka not installed. Kafka consumer disabled.")
        except Exception as e:
            logger.warning(f"Kafka consumer error: {e}")

    async def stop(self):
        if self._consumer:
            await self._consumer.stop()


# ── Singleton instances ──

_producer: Optional[KrishiKafkaProducer] = None
_local_queue: Optional[LocalMessageQueue] = None


def get_producer() -> KrishiKafkaProducer:
    global _producer
    if _producer is None:
        _producer = KrishiKafkaProducer()
    return _producer


def get_local_queue() -> LocalMessageQueue:
    global _local_queue
    if _local_queue is None:
        _local_queue = LocalMessageQueue()
    return _local_queue
