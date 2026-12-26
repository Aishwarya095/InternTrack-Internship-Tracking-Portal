"""
INTERNTRACK — Persistent SQLite Checkpointer (SqliteSaver) for LangGraph
Replaces volatile MemorySaver so paused human-in-the-loop approvals survive
server restarts and process reloads.
"""

import json
import os
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator, Optional, Sequence, Tuple

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    WRITES_IDX_MAP,
    get_checkpoint_id,
)
from langgraph.checkpoint.serde.base import SerializerProtocol

from config import DB_FILE


class SqliteSaver(BaseCheckpointSaver[str]):
    """Thread-safe persistent LangGraph checkpoint saver backed by SQLite3."""

    def __init__(self, db_path: Optional[str] = None, *, serde: Optional[SerializerProtocol] = None) -> None:
        super().__init__(serde=serde)
        self.db_path = db_path or DB_FILE
        self._lock = threading.RLock()
        self._init_tables()

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    def _init_tables(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS langgraph_checkpoints (
                        thread_id TEXT NOT NULL,
                        checkpoint_ns TEXT NOT NULL DEFAULT '',
                        checkpoint_id TEXT NOT NULL,
                        parent_checkpoint_id TEXT,
                        type TEXT NOT NULL,
                        checkpoint BLOB NOT NULL,
                        metadata_type TEXT NOT NULL,
                        metadata BLOB NOT NULL,
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
                    );
                    CREATE TABLE IF NOT EXISTS langgraph_blobs (
                        thread_id TEXT NOT NULL,
                        checkpoint_ns TEXT NOT NULL DEFAULT '',
                        channel TEXT NOT NULL,
                        version TEXT NOT NULL,
                        type TEXT NOT NULL,
                        blob BLOB,
                        PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
                    );
                    CREATE TABLE IF NOT EXISTS langgraph_writes (
                        thread_id TEXT NOT NULL,
                        checkpoint_ns TEXT NOT NULL DEFAULT '',
                        checkpoint_id TEXT NOT NULL,
                        task_id TEXT NOT NULL,
                        idx INTEGER NOT NULL,
                        channel TEXT NOT NULL,
                        type TEXT NOT NULL,
                        value BLOB,
                        task_path TEXT NOT NULL DEFAULT '',
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
                    );
                    CREATE TABLE IF NOT EXISTS langgraph_run_states (
                        run_id TEXT PRIMARY KEY,
                        lab_key TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def _load_blobs(
        self, conn: sqlite3.Connection, thread_id: str, checkpoint_ns: str, versions: ChannelVersions
    ) -> Dict[str, Any]:
        values: Dict[str, Any] = {}
        for channel, version in versions.items():
            row = conn.execute(
                """
                SELECT type, blob FROM langgraph_blobs
                WHERE thread_id = ? AND checkpoint_ns = ? AND channel = ? AND version = ?
                """,
                (thread_id, checkpoint_ns, channel, str(version)),
            ).fetchone()
            if row and row[0] != "empty":
                values[channel] = self.serde.loads_typed((row[0], row[1]))
        return values

    def _load_writes(
        self, conn: sqlite3.Connection, thread_id: str, checkpoint_ns: str, checkpoint_id: str
    ) -> list[Tuple[str, str, Any]]:
        rows = conn.execute(
            """
            SELECT task_id, channel, type, value FROM langgraph_writes
            WHERE thread_id = ? AND checkpoint_ns = ? AND checkpoint_id = ?
            ORDER BY task_id, idx
            """,
            (thread_id, checkpoint_ns, checkpoint_id),
        ).fetchall()
        return [(tid, ch, self.serde.loads_typed((vtype, val))) for tid, ch, vtype, val in rows]

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = get_checkpoint_id(config)

        with self._lock:
            conn = self._connect()
            try:
                if checkpoint_id:
                    row = conn.execute(
                        """
                        SELECT checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata_type, metadata
                        FROM langgraph_checkpoints
                        WHERE thread_id = ? AND checkpoint_ns = ? AND checkpoint_id = ?
                        """,
                        (thread_id, checkpoint_ns, checkpoint_id),
                    ).fetchone()
                else:
                    row = conn.execute(
                        """
                        SELECT checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata_type, metadata
                        FROM langgraph_checkpoints
                        WHERE thread_id = ? AND checkpoint_ns = ?
                        ORDER BY checkpoint_id DESC LIMIT 1
                        """,
                        (thread_id, checkpoint_ns),
                    ).fetchone()

                if not row:
                    return None

                cid, parent_cid, cp_type, cp_bytes, meta_type, meta_bytes = row
                checkpoint_: Checkpoint = self.serde.loads_typed((cp_type, cp_bytes))
                channel_values = self._load_blobs(conn, thread_id, checkpoint_ns, checkpoint_["channel_versions"])
                pending_writes = self._load_writes(conn, thread_id, checkpoint_ns, cid)

                return CheckpointTuple(
                    config={
                        "configurable": {
                            "thread_id": thread_id,
                            "checkpoint_ns": checkpoint_ns,
                            "checkpoint_id": cid,
                        }
                    },
                    checkpoint={**checkpoint_, "channel_values": channel_values},
                    metadata=self.serde.loads_typed((meta_type, meta_bytes)),
                    pending_writes=pending_writes,
                    parent_config=(
                        {
                            "configurable": {
                                "thread_id": thread_id,
                                "checkpoint_ns": checkpoint_ns,
                                "checkpoint_id": parent_cid,
                            }
                        }
                        if parent_cid
                        else None
                    ),
                )
            finally:
                conn.close()

    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        with self._lock:
            conn = self._connect()
            try:
                clauses = []
                params = []
                if config:
                    clauses.append("thread_id = ?")
                    params.append(config["configurable"]["thread_id"])
                    if "checkpoint_ns" in config["configurable"]:
                        clauses.append("checkpoint_ns = ?")
                        params.append(config["configurable"]["checkpoint_ns"])
                    if cid := get_checkpoint_id(config):
                        clauses.append("checkpoint_id = ?")
                        params.append(cid)
                if before and (before_cid := get_checkpoint_id(before)):
                    clauses.append("checkpoint_id < ?")
                    params.append(before_cid)

                where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
                rows = conn.execute(
                    f"""
                    SELECT thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,
                           type, checkpoint, metadata_type, metadata
                    FROM langgraph_checkpoints
                    {where_sql}
                    ORDER BY checkpoint_id DESC
                    """,
                    tuple(params),
                ).fetchall()

                yielded = 0
                for thread_id, ns, cid, parent_cid, cp_type, cp_bytes, meta_type, meta_bytes in rows:
                    metadata = self.serde.loads_typed((meta_type, meta_bytes))
                    if filter and not all(v == metadata.get(k) for k, v in filter.items()):
                        continue
                    checkpoint_: Checkpoint = self.serde.loads_typed((cp_type, cp_bytes))
                    yield CheckpointTuple(
                        config={
                            "configurable": {
                                "thread_id": thread_id,
                                "checkpoint_ns": ns,
                                "checkpoint_id": cid,
                            }
                        },
                        checkpoint={
                            **checkpoint_,
                            "channel_values": self._load_blobs(conn, thread_id, ns, checkpoint_["channel_versions"]),
                        },
                        metadata=metadata,
                        parent_config=(
                            {
                                "configurable": {
                                    "thread_id": thread_id,
                                    "checkpoint_ns": ns,
                                    "checkpoint_id": parent_cid,
                                }
                            }
                            if parent_cid
                            else None
                        ),
                        pending_writes=self._load_writes(conn, thread_id, ns, cid),
                    )
                    yielded += 1
                    if limit is not None and yielded >= limit:
                        break
            finally:
                conn.close()

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        c = checkpoint.copy()
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = c["id"]
        parent_checkpoint_id = config["configurable"].get("checkpoint_id")

        values: Dict[str, Any] = c.pop("channel_values")  # type: ignore[misc]
        cp_type, cp_bytes = self.serde.dumps_typed(c)
        meta_type, meta_bytes = self.serde.dumps_typed(metadata)

        with self._lock:
            conn = self._connect()
            try:
                for channel, version in new_versions.items():
                    if channel in values:
                        b_type, b_bytes = self.serde.dumps_typed(values[channel])
                    else:
                        b_type, b_bytes = ("empty", b"")
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO langgraph_blobs
                        (thread_id, checkpoint_ns, channel, version, type, blob)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (thread_id, checkpoint_ns, channel, str(version), b_type, b_bytes),
                    )

                conn.execute(
                    """
                    INSERT OR REPLACE INTO langgraph_checkpoints
                    (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,
                     type, checkpoint, metadata_type, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        thread_id,
                        checkpoint_ns,
                        checkpoint_id,
                        parent_checkpoint_id,
                        cp_type,
                        cp_bytes,
                        meta_type,
                        meta_bytes,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[Tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"]["checkpoint_id"]

        with self._lock:
            conn = self._connect()
            try:
                for idx, (channel, value) in enumerate(writes):
                    w_idx = WRITES_IDX_MAP.get(channel, idx)
                    if w_idx >= 0:
                        exists = conn.execute(
                            """
                            SELECT 1 FROM langgraph_writes
                            WHERE thread_id = ? AND checkpoint_ns = ? AND checkpoint_id = ?
                              AND task_id = ? AND idx = ?
                            """,
                            (thread_id, checkpoint_ns, checkpoint_id, task_id, w_idx),
                        ).fetchone()
                        if exists:
                            continue
                    v_type, v_bytes = self.serde.dumps_typed(value)
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO langgraph_writes
                        (thread_id, checkpoint_ns, checkpoint_id, task_id, idx, channel, type, value, task_path)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (thread_id, checkpoint_ns, checkpoint_id, task_id, w_idx, channel, v_type, v_bytes, task_path),
                    )
                conn.commit()
            finally:
                conn.close()

    def delete_thread(self, thread_id: str) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM langgraph_checkpoints WHERE thread_id = ?", (thread_id,))
                conn.execute("DELETE FROM langgraph_blobs WHERE thread_id = ?", (thread_id,))
                conn.execute("DELETE FROM langgraph_writes WHERE thread_id = ?", (thread_id,))
                conn.commit()
            finally:
                conn.close()


class PersistentRunStore(dict):
    """
    Dict-compatible run metadata cache backed by SQLite (langgraph_run_states)
    so pending coordinator runs survive process restarts.
    """

    def __init__(self, lab_key: str, db_path: Optional[str] = None) -> None:
        super().__init__()
        self.lab_key = lab_key
        self.db_path = db_path or DB_FILE
        self._lock = threading.RLock()

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS langgraph_run_states (
                run_id TEXT PRIMARY KEY,
                lab_key TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                updated_at REAL NOT NULL
            );
            """
        )
        return conn

    def save(self, run_id: str, data: Dict[str, Any]) -> None:
        super().__setitem__(run_id, data)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO langgraph_run_states (run_id, lab_key, payload_json, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (run_id, self.lab_key, json.dumps(data, default=str), time.time()),
                )
                conn.commit()
            finally:
                conn.close()

    def __setitem__(self, key: str, value: Dict[str, Any]) -> None:
        self.save(key, value)

    def get(self, key: str, default: Any = None) -> Any:
        val = super().get(key)
        if val is not None:
            return val
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT payload_json FROM langgraph_run_states WHERE run_id = ? AND lab_key = ?",
                    (key, self.lab_key),
                ).fetchone()
                if row:
                    loaded = json.loads(row[0])
                    super().__setitem__(key, loaded)
                    return loaded
            finally:
                conn.close()
        return default

    def __contains__(self, key: object) -> bool:
        if not isinstance(key, str):
            return False
        return self.get(key) is not None
