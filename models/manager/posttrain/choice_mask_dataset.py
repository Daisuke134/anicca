"""T-D2: Centaur-style <<choice>> token loss masking for Base-model post-training."""


def build_choice_masked_labels(
    tokens: list[str],
    token_ids: list[int],
    *,
    open_marker: str = '<<',
    close_marker: str = '>>',
    ignore_index: int = -100,
) -> list[int]:
    if len(tokens) != len(token_ids):
        raise ValueError('tokens and token_ids must have identical length')

    labels = [ignore_index] * len(token_ids)
    in_choice = False
    found_choice_token = False

    for idx, (tok, tid) in enumerate(zip(tokens, token_ids)):
        if tok == open_marker:
            in_choice = True
            continue
        if tok == close_marker:
            in_choice = False
            continue
        if in_choice:
            labels[idx] = int(tid)
            found_choice_token = True

    if not found_choice_token:
        raise ValueError('No <<choice>> token span found; refusing unmasked SFT labels')
    return labels
