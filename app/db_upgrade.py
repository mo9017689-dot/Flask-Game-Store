"""Add new columns/tables without dropping existing data."""
from sqlalchemy import inspect, text


def ensure_store_schema(db):
    db.create_all()


def ensure_schema(db):
  inspector = inspect(db.engine)

  if 'users' in inspector.get_table_names():
    cols = {c['name'] for c in inspector.get_columns('users')}
    with db.engine.connect() as conn:
      if 'is_site_owner' not in cols:
        conn.execute(text(
          'ALTER TABLE users ADD COLUMN is_site_owner BOOLEAN DEFAULT 0'
        ))
      conn.commit()

  if 'games' in inspector.get_table_names():
    cols = {c['name'] for c in inspector.get_columns('games')}
    with db.engine.connect() as conn:
      if 'cover_image' not in cols:
        conn.execute(text(
          'ALTER TABLE games ADD COLUMN cover_image VARCHAR(255) NULL'
        ))
      if 'video_path' not in cols:
        conn.execute(text(
          'ALTER TABLE games ADD COLUMN video_path VARCHAR(255) NULL'
        ))
      conn.commit()

  db.create_all()
