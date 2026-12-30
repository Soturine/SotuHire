"""One-time move of the cards that the first versions kept in a JSON file into SQLite.

The file is never changed or removed: it is the original, and a full backup is made before the
import. Cards already in SQLite are newer and win. The import is recorded in the same history the
``scripts/migrate_local_data.py`` migration uses, so neither repeats the other's work.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from modules.storage.applications import ApplicationRecord, save_in_transaction
from modules.storage.backup import create_backup
from modules.storage.database import connect_database
from modules.storage.json_recovery import json_store_lock, load_json
from modules.storage.legacy_migration import file_checksum, payload_checksum
from modules.storage.migrations import ensure_database
from modules.storage.models import StoredAnalysis

LOGGER = logging.getLogger("sotuhire.tracker")
LEGACY_CARDS_FILE = "sotuhire-history.json"
_ENTITY = "applications"

_CHECKSUMS: dict[tuple[Path, int, int], str] = {}


def adopt_legacy_cards(data_dir: Path, database_path: Path, to_row: Any) -> int:
    """Import the old cards that SQLite does not know yet and return how many entered.

    ``to_row`` turns a card into its application row. Raises ``JsonStoreError`` when the old file is
    damaged, instead of saying that there are no cards.
    """
    path = data_dir / LEGACY_CARDS_FILE
    if not path.exists():
        load_json(path, validator=_card_list, default_factory=list)  # raises if it was quarantined
        return 0
    if _already_imported(database_path, _checksum(path)):
        return 0
    with json_store_lock(path):
        checksum = _checksum(path)
        if _already_imported(database_path, checksum):
            return 0
        payloads = load_json(path, validator=_card_list, default_factory=list)
        cards = [(payload, card) for payload in payloads if (card := _read_card(payload))]
        if len(cards) < len(payloads):
            LOGGER.warning(
                "%d cartões antigos não puderam ser lidos e continuam só no arquivo original",
                len(payloads) - len(cards),
            )
        if not cards:
            return 0
        create_backup(data_dir=data_dir)
        return _import(database_path, checksum, [(raw, to_row(card)) for raw, card in cards])


def _import(
    database_path: Path, checksum: str, rows: list[tuple[dict[str, Any], ApplicationRecord]]
) -> int:
    added = 0
    with connect_database(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        known = {
            str(row[0])
            for row in connection.execute(
                """SELECT id FROM applications UNION
                SELECT entity_id FROM legacy_migration_history
                WHERE source_path = ? AND entity_type = ?""",
                (LEGACY_CARDS_FILE, _ENTITY),
            )
        }
        for raw, record in rows:
            if record.id not in known:
                save_in_transaction(connection, record)
                known.add(record.id)
                added += 1
            connection.execute(
                "INSERT OR IGNORE INTO legacy_migration_history VALUES (?, ?, ?, ?, ?, ?)",
                (
                    LEGACY_CARDS_FILE,
                    checksum,
                    _ENTITY,
                    record.id,
                    datetime.now(UTC).isoformat(),
                    payload_checksum(raw),
                ),
            )
    return added


def _already_imported(database_path: Path, checksum: str) -> bool:
    ensure_database(database_path)
    with connect_database(database_path) as connection:
        row = connection.execute(
            """SELECT 1 FROM legacy_migration_history
            WHERE source_path = ? AND source_checksum = ? AND entity_type = ? LIMIT 1""",
            (LEGACY_CARDS_FILE, checksum, _ENTITY),
        ).fetchone()
    return row is not None


def _checksum(path: Path) -> str:
    """The file's checksum, read again only when its size or modification time changes."""
    state = path.stat()
    key = (path.resolve(), state.st_mtime_ns, state.st_size)
    if key not in _CHECKSUMS:
        _CHECKSUMS[key] = file_checksum(path)
    return _CHECKSUMS[key]


def _card_list(payload: object) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        raise ValueError("Histórico local deve conter uma lista JSON.")
    return [item for item in payload if isinstance(item, dict)]


def _read_card(payload: dict[str, Any]) -> StoredAnalysis | None:
    try:
        return StoredAnalysis.model_validate(payload)
    except ValueError:
        return None
