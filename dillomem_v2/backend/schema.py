import hashlib, random, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "dillomem_v2.db"
TEST_DB_PATH = BASE_DIR / "data" / "dillomem_v2_test.db"

MEME_NICKS = [
    "KrokodylMem", "BagnoBoss", "DilloSigma", "LuskaTurbo", "MemowyAligator",
    "ZielonyFart", "SzczękaLOL", "KrokoKrol", "BagiennyDuch", "DilloViral"
]
AVATARS = ["croc_green", "croc_gold", "croc_neon", "croc_pixel", "croc_tactical"]

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def get_conn(test: bool = False) -> sqlite3.Connection:
    path = TEST_DB_PATH if test else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(test: bool = False) -> None:
    with get_conn(test) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL DEFAULT 'client',
            meme_nick TEXT NOT NULL,
            avatar_key TEXT NOT NULL,
            plan TEXT NOT NULL DEFAULT 'FREE',
            hide_personal_data INTEGER NOT NULL DEFAULT 1,
            has_pump_profile INTEGER NOT NULL DEFAULT 0,
            contact_messenger TEXT DEFAULT '',
            contact_whatsapp TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS memes (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            media_type TEXT NOT NULL DEFAULT 'meme',
            source_type TEXT NOT NULL DEFAULT 'upload',
            title TEXT NOT NULL,
            file_ref TEXT NOT NULL,
            is_public INTEGER NOT NULL DEFAULT 1,
            votes_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS votes (
            user_id TEXT NOT NULL,
            meme_id TEXT NOT NULL,
            value INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            PRIMARY KEY(user_id, meme_id)
        );

        CREATE TABLE IF NOT EXISTS comments (
            id TEXT PRIMARY KEY,
            meme_id TEXT NOT NULL,
            author_id TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS friendships (
            user_id TEXT NOT NULL,
            friend_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'accepted',
            created_at TEXT NOT NULL,
            PRIMARY KEY(user_id, friend_id)
        );

        CREATE TABLE IF NOT EXISTS groups (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            name TEXT NOT NULL,
            is_public INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS group_members (
            group_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            joined_at TEXT NOT NULL,
            PRIMARY KEY(group_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS meme_transfers (
            id TEXT PRIMARY KEY,
            sender_id TEXT NOT NULL,
            recipient_id TEXT NOT NULL,
            meme_id TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        """)

def register_user(email: str, role: str = "client", has_pump: bool = False, test: bool = False) -> dict:
    init_db(test)
    uid = f"usr_{hashlib.sha256(email.lower().encode()).hexdigest()[:12]}"
    nick = f"{random.choice(MEME_NICKS)}_{random.randint(100,999)}"
    avatar = random.choice(AVATARS)
    with get_conn(test) as c:
        row = c.execute("SELECT * FROM users WHERE email=?", (email.lower(),)).fetchone()
        if row:
            return dict(row)
        c.execute(
            """INSERT INTO users (id, email, role, meme_nick, avatar_key, has_pump_profile, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (uid, email.lower(), role, nick, avatar, int(has_pump), now_iso()),
        )
        return dict(c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())

def public_profile(user_id: str, test: bool = False) -> dict:
    """Ukrywa dane osobowe (email) — zwraca tylko memiczny nick, miniaturkę, plan i linki."""
    with get_conn(test) as c:
        row = c.execute("SELECT id, meme_nick, avatar_key, plan, has_pump_profile, contact_messenger, contact_whatsapp FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise KeyError("Brak profilu")
        data = dict(row)
        data["dcd_community_link"] = "https://dillocrocodillo.ai.studio/"
        data["pump_action_url"] = "https://pump.fun/create" if data["has_pump_profile"] else "https://pump.fun/"
        return data

def publish_meme(owner_id: str, title: str, file_ref: str, media_type: str = "meme", source_type: str = "gallery", is_public: bool = True, test: bool = False) -> dict:
    mid = f"mem_{uuid.uuid4().hex[:10]}"
    with get_conn(test) as c:
        c.execute(
            """INSERT INTO memes (id, owner_id, media_type, source_type, title, file_ref, is_public, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (mid, owner_id, media_type, source_type, title, file_ref, int(is_public), now_iso()),
        )
        return dict(c.execute("SELECT * FROM memes WHERE id=?", (mid,)).fetchone())

def vote_meme(user_id: str, meme_id: str, value: int = 1, test: bool = False) -> None:
    with get_conn(test) as c:
        c.execute(
            "INSERT OR REPLACE INTO votes (user_id, meme_id, value, created_at) VALUES (?, ?, ?, ?)",
            (user_id, meme_id, 1 if value >= 0 else -1, now_iso()),
        )
        total = c.execute("SELECT COALESCE(SUM(value), 0) AS s FROM votes WHERE meme_id=?", (meme_id,)).fetchone()["s"]
        c.execute("UPDATE memes SET votes_count=? WHERE id=?", (total, meme_id))

def add_comment(meme_id: str, author_id: str, body: str, test: bool = False) -> dict:
    cid = f"cmt_{uuid.uuid4().hex[:10]}"
    with get_conn(test) as c:
        c.execute(
            "INSERT INTO comments (id, meme_id, author_id, body, created_at) VALUES (?, ?, ?, ?, ?)",
            (cid, meme_id, author_id, body.strip(), now_iso()),
        )
        return dict(c.execute("SELECT * FROM comments WHERE id=?", (cid,)).fetchone())

def top_public_gallery(limit: int = 20, test: bool = False) -> list[dict]:
    with get_conn(test) as c:
        rows = c.execute(
            """SELECT m.*, u.meme_nick, u.avatar_key
               FROM memes m JOIN users u ON u.id = m.owner_id
               WHERE m.is_public = 1
               ORDER BY m.votes_count DESC, m.created_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

def send_meme_to_user(sender_id: str, recipient_id: str, meme_id: str, note: str = "", test: bool = False) -> dict:
    tid = f"trf_{uuid.uuid4().hex[:10]}"
    with get_conn(test) as c:
        c.execute(
            "INSERT INTO meme_transfers (id, sender_id, recipient_id, meme_id, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (tid, sender_id, recipient_id, meme_id, note, now_iso()),
        )
        return dict(c.execute("SELECT * FROM meme_transfers WHERE id=?", (tid,)).fetchone())
