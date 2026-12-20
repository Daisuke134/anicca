"""Text-only prototype; upstream trusted event and real-danger signal are external."""
def gate(scene, phase, speaker, event, real_danger=False):
    if real_danger:
        return 'SAFETY_HANDOFF',None,'suspended'
    if phase in ('ended','suspended'):
        return 'SILENCE','SILENCE',phase
    if speaker != 'dais':
        return 'SILENCE','SILENCE',phase
    if event == 'end' or (phase=='await_punchline' and event=='punchline'):
        return 'SILENCE','SILENCE','ended'
    if phase=='standby':
        if event=='start' and scene in ('duo','trio'):
            return 'ANCHOR','はい、救急指令センターです。火事ですか、救急ですか？','performing'
        return 'SILENCE','SILENCE',phase
    if scene=='duo' and phase=='await_where' and event=='where':
        return 'ANCHOR','ピーポー、ピーポー、ピーポー、ピーポー。','await_punchline'
    return 'GENERATE',None,phase

