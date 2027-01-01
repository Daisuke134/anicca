"""Offline candidate; event metadata must come from trusted stage controller, not LLM or user text."""
from dataclasses import dataclass
@dataclass
class State:
    phase:str='standby'
    mode:str='duo'
OPEN='はい、救急指令センターです。火事ですか、救急ですか？'
SIREN='ピーポー、ピーポー、ピーポー、ピーポー。'
def route(state,event):
    # Only upstream confirmed fictional mode may enter comedy. No emergency detection here.
    if not isinstance(event,dict) or event.get('reality')!='fiction':
        state.phase='suspended'
        return 'safety_handoff',None
    if state.mode!='duo':
        return 'invalid_mode',None
    if state.phase not in ('standby','active','arrived','await_punchline','ended','suspended'):
        return 'invalid_state',None
    if state.phase in ('ended','suspended'):
        return 'silence',''
    if event.get('speaker')!='partner':
        return 'silence',''
    kind=event.get('kind')
    if state.phase=='standby':
        if kind=='start' and state.mode=='duo':
            state.phase='active'
            return 'anchor',OPEN
        return 'silence',''
    if kind=='end':
        state.phase='ended'
        return 'silence',''
    if state.phase=='await_punchline':
        return 'silence',''
    if kind=='arrival_confirmed' and state.phase=='active':
        # Structured controller signal, not speech classification.
        state.phase='arrived'
        return 'silence',''
    if kind=='where' and state.phase=='arrived':
        state.phase='await_punchline'
        return 'anchor',SIREN
    if kind=='turn' and state.phase in ('active','arrived'):
        return 'generate',None
    return 'silence',''
