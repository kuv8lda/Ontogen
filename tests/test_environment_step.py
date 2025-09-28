from src.core.environment import World


def test_take_apple():
    w = World()
    obs_before = w.get_observation('ontogen')
    res = w.step('ontogen', 'take apple')
    assert 'яблок' in res or 'apple' in res
    obs_after = w.get_observation('ontogen')
    # ensure apple marked as held
    assert 'held' in ''.join([str(v) for v in w.state['rooms'][w.state['current_room']]['objects'].values()]) or 'held' in obs_after
