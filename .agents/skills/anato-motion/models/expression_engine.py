"""Deterministic stylized expression controls; not diagnostic facial analysis."""
from math import exp
from motion_engine import ease
EXPRESSIONS=('neutral','friendly','pain','effort','surprise')

def sample_expression(expression, seconds, time, state=None):
    if expression not in EXPRESSIONS or seconds<=0 or not 0<=time<=seconds:
        raise ValueError('Invalid expression or time')
    t=time*6/seconds; u=time/seconds
    env=ease((u-.08)/.25)*(1-ease((u-.76)/.24))
    state=state or {}
    pain=max(state.get('discomfort',0),env if expression=='pain' else 0)
    effort=max(state.get('effort',0),env if expression=='effort' else 0)
    surprise=max(state.get('surprise',0),env if expression=='surprise' else 0)
    smile=(1 if expression=='friendly' else .15)*ease((t-.7)/1.2)*(1-.35*ease((t-4.6)/1.0))*(1-max(pain,effort,surprise))
    blink=max(exp(-((t-1.1)/.078)**2),exp(-((t-4.3)/.075)**2))
    aperture=max(.035,min(1.23,(1-.58*pain-.42*effort+.23*surprise)*(1-.975*blink)))
    return dict(smile=smile,pain=pain,effort=effort,surprise=surprise,aperture=aperture,
                brow_inner=.055*pain-.04*effort+.085*surprise,
                brow_outer=-.035*pain-.035*effort+.075*surprise,
                mouth_open=.085*surprise+.025*effort+.022*pain,
                mouth_corner=.055+.026*smile-.105*pain-.065*effort-.03*surprise)
