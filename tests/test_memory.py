from riak_os.memory import classify, policy_for, can_publish_minimum
from riak_os.models import MemoryTier


def test_tiers():
    assert classify(1.5) is MemoryTier.BELOW_2GB
    assert classify(2) is MemoryTier.TWO_GB
    assert classify(8) is MemoryTier.FOUR_GB_PLUS


def test_minimum_not_published_without_tests():
    assert not can_publish_minimum(False)