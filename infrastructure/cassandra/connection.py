from pathlib import Path
import time

from config import settings

_cluster = None
_session = None


def get_cassandra_session():
    global _cluster, _session
    if _session:
        return _session

    from cassandra.cluster import Cluster
    from cassandra.policies import DCAwareRoundRobinPolicy

    _cluster = Cluster(
        contact_points=list(settings.cassandra_hosts),
        port=settings.cassandra_port,
        load_balancing_policy=DCAwareRoundRobinPolicy(local_dc=settings.cassandra_datacenter),
    )
    _session = _cluster.connect(settings.cassandra_keyspace)
    return _session


def init_schema(retries: int = 20, delay_seconds: float = 5.0) -> None:
    from cassandra.cluster import Cluster
    from cassandra.policies import DCAwareRoundRobinPolicy

    schema_path = Path(__file__).with_name("schema.cql")
    statements = [part.strip() for part in schema_path.read_text(encoding="utf-8").split(";") if part.strip()]
    last_error = None
    for _ in range(retries):
        try:
            cluster = Cluster(
                contact_points=list(settings.cassandra_hosts),
                port=settings.cassandra_port,
                load_balancing_policy=DCAwareRoundRobinPolicy(local_dc=settings.cassandra_datacenter),
            )
            session = cluster.connect()
            for statement in statements:
                session.execute(statement)
            session.shutdown()
            cluster.shutdown()
            return
        except Exception as exc:
            last_error = exc
            time.sleep(delay_seconds)
    raise RuntimeError(f"Could not initialize Cassandra schema: {last_error}") from last_error
