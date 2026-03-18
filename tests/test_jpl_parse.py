"""Parse sample JPL Horizons API vector block (no network)."""

from celestial_mechanics.jpl_horizons_live import parse_horizons_api_vector_block

SAMPLE_API = """
$$SOE
2460752.500000000, A.D. 2025-Mar-18 00:00:00.0000, -4.756132642665808E+07,  2.256827707336545E+07,  6.206696264952677E+06, -3.090748867290317E+01, -4.195031743960127E+01, -5.933812984699909E-01,  1.768182329345003E+02,  5.300877267065041E+07,  9.801619747864786E+00,
2460753.500000000, A.D. 2025-Mar-19 00:00:00.0000, -5.007325824086921E+07,  1.887386416113078E+07,  6.135179762739170E+06, -2.723694324243256E+01, -4.350975813117309E+01, -1.057488901918157E+00,  1.796667492428164E+02,  5.386273637637357E+07,  9.954142317649092E+00,
$$EOE
"""


def test_parse_jpl_vector_block():
    d = parse_horizons_api_vector_block(SAMPLE_API)
    assert d["meta"]["n_points"] == 2
    assert d["position_m"].shape == (2, 3)
    assert d["velocity_m_s"].shape == (2, 3)
    assert d["seconds_elapsed"][1] == 86400.0
