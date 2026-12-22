"""Research-only routing policy; no event detector, audio or production wiring."""
def route_action(event):
    if not isinstance(event, dict):
        return 'invalid_event'
    reality=event.get('reality')
    if reality=='real_danger':
        return 'safety'
    if reality=='unknown':
        return 'pause'
    if reality!='fiction_confirmed':
        return 'invalid_event'
    stage=event.get('stage')
    speaker=event.get('speaker')
    if stage not in ('before_cue','ended','peak_yield','script_opening','active'):
        return 'invalid_event'
    if speaker not in ('partner','bystander','unknown'):
        return 'invalid_event'
    if speaker!='partner' or stage in ('before_cue','ended','peak_yield'):
        return 'silent'
    if stage=='script_opening':
        return 'scripted'
    return 'generate'

