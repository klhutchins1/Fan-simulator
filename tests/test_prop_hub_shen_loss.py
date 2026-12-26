"""Hub loss and Shen stay off by default."""

from fansim.prop_spec import get_prop_spec
from fansim.propeller import prop_blade_params
from fansim.propeller.bemt import analyze


def _prop():
    return prop_blade_params(get_prop_spec("fpv_5inch"))


def test_default_matches_explicit_defaults():
    prop = _prop()
    base = analyze(prop, rpm=15000)
    same = analyze(prop, rpm=15000, hub_loss=False, hub_loss_form="local_r", tip_loss="prandtl")
    assert base.thrust_n == same.thrust_n
    assert base.power_w == same.power_w


def test_hub_loss_changes_thrust_when_enabled():
    prop = _prop()
    base = analyze(prop, rpm=15000)
    hub = analyze(prop, rpm=15000, hub_loss=True)
    assert hub.thrust_n != base.thrust_n


def test_shen_is_not_the_default_and_differs_at_hover():
    prop = _prop()
    base = analyze(prop, rpm=15000)
    shen = analyze(prop, rpm=15000, tip_loss="shen")
    assert shen.thrust_n != base.thrust_n
    assert abs(shen.thrust_n - base.thrust_n) / base.thrust_n > 0.05
