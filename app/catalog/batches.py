from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.log import get_logger

logger = get_logger(__name__)

# deliveries carried over from base_tracks are the only ones with no
# served_from: batches are recorded for everything newer
LEGACY = "d.served_from IS NULL"

# deliveries of an inferred batch with the album each one turned out to be on
_BATCH_ALBUMS = f"""
    SELECT d.id AS delivery_id, d.batch_id, t.album_id, d.created_at
    FROM deliveries d
    JOIN batches b ON b.id = d.batch_id
    JOIN track_links l ON (l.provider, l.external_id) = (d.provider, d.external_id)
    JOIN tracks t ON t.id = l.track_id
    WHERE {LEGACY} AND b.inferred AND b.entity_type = 'ALBUM' AND b.album_id IS NULL
      AND t.album_id IS NOT NULL
"""


async def infer_batches(session: AsyncSession) -> None:
    """Guesses batches among deliveries made before batches were recorded.

    Two things count as a batch: a "download all" run (carried over by the
    0002 migration, split by album here) and a user having every track of an
    album, however they got them. A user who pressed "download all" on a big
    album did not pick each of those tracks, and stats should not say they did.

    Safe to run any number of times."""
    pending = (await session.execute(text(f"""
        SELECT count(*)
        FROM deliveries d
        JOIN track_links l ON (l.provider, l.external_id) = (d.provider, d.external_id)
        WHERE {LEGACY} AND l.fetched_at IS NULL AND l.attempts < 3
    """))).scalar_one()
    if pending:
        # albums of a run are not known yet: splitting now would guess wrong
        logger.info(f"not inferring batches yet, {pending} old deliveries unresolved")
        return

    await _split_runs_by_album(session)
    await _whole_albums(session)


async def _split_runs_by_album(session: AsyncSession) -> None:
    # two albums downloaded back to back went into one run: every album after
    # the first one of a run gets a batch of its own
    moved = await session.execute(text(f"""
        WITH tagged AS ({_BATCH_ALBUMS}),
        firsts AS (
            SELECT DISTINCT ON (batch_id) batch_id, album_id
            FROM tagged ORDER BY batch_id, created_at
        ),
        extra AS (
            SELECT t.batch_id, t.album_id, min(t.created_at) AS started_at, max(t.created_at) AS finished_at,
                   nextval(pg_get_serial_sequence('batches', 'id')) AS new_id
            FROM tagged t
            JOIN firsts f USING (batch_id)
            WHERE t.album_id <> f.album_id
            GROUP BY t.batch_id, t.album_id
        ),
        created AS (
            INSERT INTO batches (id, user_id, provider, entity_type, album_id, inferred, started_at, finished_at)
            SELECT e.new_id, b.user_id, b.provider, b.entity_type, e.album_id, true, e.started_at, e.finished_at
            FROM extra e JOIN batches b ON b.id = e.batch_id
            RETURNING id
        )
        UPDATE deliveries d SET batch_id = e.new_id
        FROM tagged t
        JOIN extra e USING (batch_id, album_id)
        WHERE d.id = t.delivery_id
    """))
    if moved.rowcount:
        logger.info(f"moved {moved.rowcount} deliveries into batches of their own album")

    # each run now has one album
    await session.execute(text(f"""
        UPDATE batches b SET album_id = s.album_id
        FROM (SELECT DISTINCT ON (batch_id) batch_id, album_id
              FROM ({_BATCH_ALBUMS}) t ORDER BY batch_id, created_at) s
        WHERE b.id = s.batch_id
    """))
    await _fill_batch_details(session)


async def _whole_albums(session: AsyncSession) -> None:
    # every track of the album, a few tracks at least: a single is a choice
    created = await session.execute(text(f"""
        WITH owned AS (
            SELECT d.id AS delivery_id, d.user_id, d.provider, d.created_at, t.id AS track_id, t.album_id
            FROM deliveries d
            JOIN track_links l ON (l.provider, l.external_id) = (d.provider, d.external_id)
            JOIN tracks t ON t.id = l.track_id
            WHERE {LEGACY} AND d.batch_id IS NULL AND t.album_id IS NOT NULL
        ),
        whole AS (
            SELECT o.user_id, o.album_id,
                   mode() WITHIN GROUP (ORDER BY o.provider) AS provider,
                   min(o.created_at) AS started_at, max(o.created_at) AS finished_at,
                   nextval(pg_get_serial_sequence('batches', 'id')) AS new_id
            FROM owned o
            JOIN albums a ON a.id = o.album_id
            WHERE a.track_count >= 2
            GROUP BY o.user_id, o.album_id, a.track_count
            HAVING count(DISTINCT o.track_id) >= a.track_count
        ),
        created AS (
            INSERT INTO batches (id, user_id, provider, entity_type, album_id, inferred, started_at, finished_at)
            SELECT new_id, user_id, provider, 'ALBUM', album_id, true, started_at, finished_at
            FROM whole
            RETURNING id
        )
        UPDATE deliveries d SET batch_id = w.new_id
        FROM owned o
        JOIN whole w USING (user_id, album_id)
        WHERE d.id = o.delivery_id
    """))
    if created.rowcount:
        logger.info(f"{created.rowcount} old deliveries turned out to be whole albums")
    await _fill_batch_details(session)


async def _fill_batch_details(session: AsyncSession) -> None:
    await session.execute(text("""
        UPDATE batches b
        SET title = a.title,
            external_id = coalesce(b.external_id, (
                SELECT al.external_id FROM album_links al
                WHERE al.album_id = a.id AND al.provider = b.provider
                ORDER BY al.external_id LIMIT 1
            )),
            track_count = (SELECT count(*) FROM deliveries d WHERE d.batch_id = b.id),
            started_at = (SELECT min(created_at) FROM deliveries d WHERE d.batch_id = b.id),
            finished_at = (SELECT max(created_at) FROM deliveries d WHERE d.batch_id = b.id)
        FROM albums a
        WHERE b.inferred AND a.id = b.album_id AND b.title IS NULL
    """))
