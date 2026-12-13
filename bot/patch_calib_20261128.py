# -*- coding: utf-8 -*-
"""One-off patch (2026-11-28 19:45): calibrate the spar model from measurement and split the
time by measured rates.  Live data: the model predicted 206 experience/h for sparring the
waiters, the measurement was 10/h (my deflection rate is 10 %, not the modelled 66 %), while
the farm yields 130/h.  The share between the farm and the spar now follows the measured
rates; each spar block recalibrates its own model.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


# (1) the rate is multiplied by the calibration factor
rep("""    rate = k * q * 3600 * D * 0.61 * up
    return dict(D=D, k=k, rate=rate, per_copy=per_copy, uptime=up, sword=False)""",
    """    raw = k * q * 3600 * D * 0.61 * up
    calib = S.get('spar_calib', 1.0)
    return dict(D=D, k=k, rate=raw * calib, raw=raw, per_copy=per_copy, uptime=up, sword=False)""")

# (2) the spar block measures and recalibrates
rep("""    active_stop(p)
    st = hp(p)
    S['brawl_hits'] = S.get('brawl_hits', 0) + hits
    S['brawl_losses'] = S.get('brawl_losses', 0) + losses
    save_state()""",
    """    active_stop(p)
    st = hp(p)
    S['brawl_hits'] = S.get('brawl_hits', 0) + hits
    S['brawl_losses'] = S.get('brawl_losses', 0) + losses
    # recalibrate: what the hour actually brought vs what the model promised (the model's
    # deflection share is systematically optimistic while the parry levels are still low)
    gain = st['exp'][0] - st0['exp'][0]
    mins = max(2.0, (time.time() - t0) / 60.0)
    if m.get('raw'):
        ratio = (gain * 60.0 / mins) / m['raw']
        if 0.001 <= ratio <= 10:
            S['spar_calib'] = round(0.5 * S.get('spar_calib', 1.0) + 0.5 * ratio, 4)
            log('spar calibration: measured %.0f/h vs model %.0f/h -> calib %.3f' % (
                gain * 60.0 / mins, m['raw'], S['spar_calib']))
    save_state()""")

# the block needs st0 (the exp at its start)
rep("""    k, D = m['k'], m['D']
    t0 = time.time()
    hits = losses = refused = strikes = 0""",
    """    k, D = m['k'], m['D']
    t0 = time.time()
    st0 = dict(st)
    hits = losses = refused = strikes = 0""")

# (3) the share between the farm and the spar follows the measured rates
rep("""    p_ = punch[0]
    share = 0.75 if p_ >= 0.25 else 0.6 if p_ >= 0.15 else 0.45 if p_ >= 0.08 else 0.3
    if brawl[0]['D'] < 0.6:
        share = min(1.0, share + 0.3)
    tf, ts = S.get('t_farm', 0.0), S.get('t_spar', 0.0)
    behind = tf / (tf + ts) < share if tf + ts >= 1e-6 else share >= 0.5   # the fist is behind its share
    return ('farm' if behind else 'spar'), lesson, (punch, brawl)""",
    """    # the share follows the measured rates: the farm gives a hit chance per strike
    # (strike_rate is measured per target in the farm block), the spar rate is calibrated
    # after every spar block; the spar keeps a floor of 15 % for the parry points
    srate = S.get('strike_rate', {}).get(punch[1][2]) if punch else None
    farm_rate = (srate or 15.0) * 60 * punch[0] if punch else 0.0
    spar_rate = brawl[0]['rate'] if brawl else 0.0
    if farm_rate + spar_rate <= 0:
        share = 0.5
    else:
        share = farm_rate / (farm_rate + spar_rate)
    share = min(share, 0.85)
    tf, ts = S.get('t_farm', 0.0), S.get('t_spar', 0.0)
    behind = tf / (tf + ts) < share if tf + ts >= 1e-6 else share >= 0.5   # the fist is behind its share
    return ('farm' if behind else 'spar'), lesson, (punch, brawl)""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
