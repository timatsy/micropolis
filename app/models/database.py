from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session

from app.config.settings import DATABASE

class Base(DeclarativeBase):
    pass

def make_engine(path=DATABASE):
    engine = create_engine(URL.create("sqlite", database=str(path)),
                           connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def configure(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine

def initialize(engine):
    from app.config.products import CATALOG, PLANS, PREMIUM, plan_terms
    from app.models import account, event, metric, policy, product, user
    Base.metadata.create_all(engine)
    migrations = {
        "policies": {"user_id": "TEXT REFERENCES users(id)"},
        "events": {"submitted_by": "TEXT REFERENCES users(id)", "description": "TEXT", "photo_path": "TEXT"},
        "metrics": {"verdict_correct": "BOOLEAN"},
    }
    with engine.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        tables = {r[0] for r in conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'")}
        for table, additions in migrations.items():
            columns = {r[1] for r in conn.exec_driver_sql(f"PRAGMA table_info({table})")}
            for column, definition in additions.items():
                if column not in columns:
                    conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        if "claims" in tables:
            conn.exec_driver_sql("""INSERT OR IGNORE INTO events (id, policy_id, event, happened, damage, result)
                                    SELECT id, policy_id, event, happened, damage, result FROM claims""")
        with Session(bind=conn) as session:
            for plan_id, (name, codes) in PLANS.items():
                session.merge(product.InsuranceProduct(id=plan_id, name=name,
                                                       terms=plan_terms(codes), premium=PREMIUM, limit=0))
            session.flush()
            for sku, (name, price, plan_id) in CATALOG.items():
                session.merge(product.Product(id=sku, name=name, price=price,
                                              category=PLANS[plan_id][0], insurance_id=plan_id))
            session.flush()
