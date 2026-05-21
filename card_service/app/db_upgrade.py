from sqlalchemy import inspect, text


def ensure_card_schema(db):
    inspector = inspect(db.engine)
    if 'cards' not in inspector.get_table_names():
        return
    cols = {c['name'] for c in inspector.get_columns('cards')}
    if 'pan_encrypted' not in cols:
        with db.engine.connect() as conn:
            conn.execute(text('ALTER TABLE cards ADD COLUMN pan_encrypted TEXT NULL'))
            conn.commit()
