"""Fukano wake score stays off unless enabled. 1975 width is first power."""

from fansim.acoustics.fukano_wake import fukano_wake_score, laminar_two_delta_m, sound_power_w_1975


def _station(te_m: float) -> dict:
    return {
        "r_m": 0.04,
        "dr_m": 0.002,
        "chord_m": 0.025,
        "w_m_s": 10.0,
        "te_m": te_m,
        "reynolds": 15000.0,
    }


def test_disabled_returns_none():
    assert fukano_wake_score([_station(0.0)], n_blades=9) is None
    assert sound_power_w_1975([_station(0.0)]) is None


def test_1975_width_uses_first_power():
    thin = fukano_wake_score([_station(0.0)], n_blades=1, enable=True)
    thick = fukano_wake_score([_station(0.0006)], n_blades=1, enable=True)
    width0 = laminar_two_delta_m(0.025, 15000.0)
    width1 = 0.0006 + width0
    assert thin["relative_score"] == width0 * 10.0 ** 6 * 0.002
    assert thick["relative_score"] / thin["relative_score"] == width1 / width0
    assert thick["rel_db"] > thin["rel_db"]


def test_optimizer_noise_does_not_import_the_helper():
    text = open("fansim/optimize/objectives.py", encoding="utf-8").read()
    assert "fukano_wake" not in text
