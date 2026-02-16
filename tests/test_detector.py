from ragequit_detector.detector import RageDetector


def test_rage_score_high_for_fast_angry_typing() -> None:
    detector = RageDetector()
    start = 1000.0

    timestamps = [start + (i * 0.06) for i in range(40)]
    for index, ts in enumerate(timestamps):
        detector.record_key_event(timestamp=ts, is_anger=(index % 2 == 0), is_repeat=(index % 3 == 0))

    metrics = detector.compute_metrics(now=timestamps[-1])
    assert metrics.rage_score >= 0.64


def test_trigger_requires_two_consecutive_checks_and_cooldown() -> None:
    detector = RageDetector(cooldown_seconds=60)
    start = 1000.0

    for i in range(45):
        ts = start + (i * 0.05)
        detector.record_key_event(timestamp=ts, is_anger=True, is_repeat=(i % 2 == 0))

    first = detector.check_trigger(now=start + 4.0, threshold=0.65)
    second = detector.check_trigger(now=start + 4.5, threshold=0.65)
    third = detector.check_trigger(now=start + 5.0, threshold=0.65)

    assert not first.should_trigger
    assert second.should_trigger
    assert not third.should_trigger

    # Feed a fresh burst after cooldown; old events are out of the 5s window.
    for i in range(45):
        ts = start + 66.0 + (i * 0.05)
        detector.record_key_event(timestamp=ts, is_anger=True, is_repeat=(i % 2 == 0))

    after_cooldown = detector.check_trigger(now=start + 69.5, threshold=0.65)
    immediate_next = detector.check_trigger(now=start + 70.0, threshold=0.65)
    assert after_cooldown.should_trigger
    assert not immediate_next.should_trigger


def test_rage_score_low_for_sparse_typing() -> None:
    detector = RageDetector()
    start = 1000.0

    for i in range(4):
        detector.record_key_event(timestamp=start + i * 1.5, is_anger=False, is_repeat=False)

    metrics = detector.compute_metrics(now=start + 4.5)
    assert metrics.rage_score < 0.2
