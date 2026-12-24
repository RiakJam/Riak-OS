from riak_os.models import Gate, GateStatus
from riak_os.gates import GateEngine


def test_pilot_requires_all_gates_pass():
    engine = GateEngine([Gate("g1", "alpha", "desc", ["evidence"])])
    assert not engine.pilot_approved()
    engine.record("g1", GateStatus.PASS, "done")
    assert engine.pilot_approved()