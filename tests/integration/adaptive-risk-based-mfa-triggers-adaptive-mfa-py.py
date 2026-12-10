import numpy as np

def generate_mfa_signal(
    geo_signal, device_signal, behavior_signal, risk_score
):
    signals = np.array([geo_signal, device_signal, behavior_signal])
    return np.sum(signals * risk_score)

def get_mfa_required(risk_score):
    mfa_required = risk_score > 0.5
    return mfa_required

def adaptive_mfa_trigger(
    geo_signal, device_signal, behavior_signal, risk_score
):
    mfa_signal = generate_mfa_signal(
        geo_signal, device_signal, behavior_signal, risk_score
    )
    mfa_required = get_mfa_required(mfa_signal)
    return mfa_required

def test_adaptive_mfa_trigger_happy_path():
    geo_signal = 0.5
    device_signal = 0.3
    behavior_signal = 0.2
    risk_score = 0.6
    assert adaptive_mfa_trigger(
        geo_signal, device_signal, behavior_signal, risk_score
    ) == True

def test_adaptive_mfa_trigger_failure_path():
    geo_signal = 0.5
    device_signal = 0.3
    behavior_signal = 0.2
    risk_score = 0
    assert adaptive_mfa_trigger(
        geo_signal, device_signal, behavior_signal, risk_score
    ) == False
