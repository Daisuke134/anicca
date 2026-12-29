"""Per-user digital twin on Mem0 OSS (Apache-2.0, https://github.com/mem0ai/mem0).

One user, one twin: the twin is the set of Mem0 memories stored under that
user's pseudonymous subject (never a name or email), plus one profile memory
holding the Big Five scores computed from the onboarding answers. Nothing here
simulates behaviour; it stores, recalls and deletes per-person facts. The
simulation claim is gated on a measured agreement metric (see the twin2k runs).
"""
import json
import os

# Twin-2K-500 personality scale: 44-item Big Five (BFI-44; John et al., 1999).
# The app asks five original scenario questions that map onto these factors: (key, reversed?)
FACTORS = {
    'extraversion': (('b5_e1', False), ('b5_e2', True)),
    'agreeableness': (('b5_a1', False), ('b5_a2', True)),
    'conscientiousness': (('b5_c1', False), ('b5_c2', True)),
    'neuroticism': (('b5_n1', False), ('b5_n2', True)),
    'openness': (('b5_o1', False), ('b5_o2', True)),
}
PROFILE_KIND = 'twin_profile'
EPISODIC_DIFF_KIND = 'episodic_diff'
BELIEF_STATE_KIND = 'belief_state'
HABIT_ONTOLOGY_KIND = 'habit_ontology'
_STRUCTURED_KINDS = frozenset({PROFILE_KIND, EPISODIC_DIFF_KIND, BELIEF_STATE_KIND, HABIT_ONTOLOGY_KIND})

# App option ids -> plain meaning, so the profile text is readable by the model.
SEMANTIC = {
    'sleep': {'5': 'under 5 hours', '57': '5-7 hours', '79': '7-9 hours', '9': 'over 9 hours'},
    'morning': {'e': 'getting out of bed is very easy', 'm': 'getting out of bed is sometimes easy',
                'h': 'getting out of bed is a hard struggle'},
    'overwhelm': {'ow1': 'almost never overwhelmed', 'ow2': 'sometimes overwhelmed',
                  'ow3': 'often overwhelmed', 'ow4': 'almost always overwhelmed'},
    'support': {'sp1': 'a big circle of support', 'sp2': 'a few people', 'sp3': 'one or two people',
                'sp4': 'hardly anyone'},
    'routine': {'rt1': 'happy with current routine', 'rt2': 'routine is okay',
                'rt3': 'wants to improve routine'},
}


def big_five(answers):
    """Score 1-5 items; reversed items use 6-x. Missing/invalid items -> factor omitted."""
    out = {}
    for factor, items in FACTORS.items():
        vals = []
        for key, rev in items:
            try:
                v = int(answers[key])
            except (KeyError, TypeError, ValueError):
                break
            if not 1 <= v <= 5:
                break
            vals.append(6 - v if rev else v)
        else:
            out[factor] = sum(vals) / len(vals)
    return out


def build_profile(answers):
    prof = {'big_five': big_five(answers)}
    for k in ('risk', 'loss', 'sleep', 'goal_text', 'morning', 'overwhelm', 'support', 'routine'):
        v = answers.get(k)
        if isinstance(v, (str, int, float)) and str(v).strip():
            prof[k] = SEMANTIC.get(k, {}).get(str(v).strip(), str(v))[:200]
    return prof


def profile_text(profile):
    return 'Twin profile: ' + json.dumps(profile, sort_keys=True, ensure_ascii=False)


class TwinMemory:
    def __init__(self, memory):
        self.m = memory

    _shared = None

    @classmethod
    def from_env(cls, base_dir=None):
        # Mem0 keeps a process-wide local Qdrant lock (entity store), so one instance per process.
        if cls._shared is None:
            cls._shared = cls._build(base_dir)
        return cls._shared

    @staticmethod
    def _store_cfg(d, dims):
        # Qdrant Cloud (free tier) when MANAGER_TWIN_QDRANT_URL is set: memories survive
        # restarts of an ephemeral host. Otherwise local on-disk Qdrant under d.
        url = os.environ.get('MANAGER_TWIN_QDRANT_URL')
        cfg = {'embedding_model_dims': dims, 'collection_name': 'twin'}
        if url:
            cfg.update({'url': url, 'api_key': os.environ.get('MANAGER_TWIN_QDRANT_API_KEY')})
        else:
            cfg['path'] = d + '/qdrant'
        return cfg

    @classmethod
    def _build(cls, base_dir=None):
        from mem0 import Memory
        d = base_dir or os.environ.get('MANAGER_TWIN_DIR', '/tmp/manager-twin')
        os.makedirs(d, exist_ok=True)
        model = os.environ.get('MANAGER_TWIN_EMBED_MODEL',
                               'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
        dims = int(os.environ.get('MANAGER_TWIN_EMBED_DIMS', '384'))
        cfg = {'embedder': {'provider': 'fastembed', 'config': {'model': model}},
               'vector_store': {'provider': 'qdrant', 'config': cls._store_cfg(d, dims)},
               'history_db_path': d + '/history.db'}
        if os.environ.get('OPENAI_API_KEY') or os.environ.get('MANAGER_TWIN_LLM'):
            cfg['llm'] = {'provider': 'openai', 'config': {'model': os.environ.get(
                'MANAGER_TWIN_LLM', 'gpt-5-mini')}}
        else:  # no LLM key: facts are stored verbatim (infer=False), still per user
            cfg['llm'] = {'provider': 'openai', 'config': {'model': 'gpt-5-mini', 'api_key': 'unused'}}
        return cls(Memory.from_config(cfg))

    @staticmethod
    def _items(res):
        return res.get('results', []) if isinstance(res, dict) else list(res or [])

    def _all(self, subject):
        return self._items(self.m.get_all(filters={'user_id': subject}, limit=1000))

    def create(self, subject, answers):
        """Idempotent: replaces this subject's profile memory, so exactly one profile exists."""
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == PROFILE_KIND:
                self.m.delete(it['id'])
        profile = build_profile(answers)
        self.m.add(profile_text(profile), user_id=subject, infer=False,
                   metadata={'kind': PROFILE_KIND})
        return profile

    def profile(self, subject):
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == PROFILE_KIND:
                return json.loads(it['memory'].split('Twin profile: ', 1)[1])
        return None

    def habits(self, subject):
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == HABIT_ONTOLOGY_KIND:
                try:
                    data = json.loads(it['memory'])
                except (TypeError, ValueError):
                    return []
                return data if isinstance(data, list) else []
        return []

    def save_habits(self, subject, habits):
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == HABIT_ONTOLOGY_KIND:
                self.m.delete(it['id'])
        self.m.add(json.dumps(habits, sort_keys=True, ensure_ascii=False),
                   user_id=subject, infer=False, metadata={'kind': HABIT_ONTOLOGY_KIND})
        return habits

    def recall(self, subject, query, limit=5):
        res = self._items(self.m.search(query, filters={'user_id': subject}, limit=limit))
        return [r['memory'] for r in res if (r.get('metadata') or {}).get('kind') not in _STRUCTURED_KINDS]

    def remember(self, subject, user_message, reply=None):
        """Called only when the user consented to learning."""
        if os.environ.get('OPENAI_API_KEY') or os.environ.get('MANAGER_TWIN_LLM'):
            msgs = [{'role': 'user', 'content': user_message}]
            if reply:
                msgs.append({'role': 'assistant', 'content': reply})
            self.m.add(msgs, user_id=subject)
        else:
            self.m.add(user_message[:500], user_id=subject, infer=False, metadata={'kind': 'user_said'})

    def stats(self, subject):
        items = self._all(subject)
        return {'memories': len(items),
                'profiles': sum(1 for i in items if (i.get('metadata') or {}).get('kind') == PROFILE_KIND)}

    def delete(self, subject):
        self.m.delete_all(user_id=subject)

    def belief_state(self, subject):
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == BELIEF_STATE_KIND:
                return json.loads(it['memory'])
        return None

    def episodic_diffs(self, subject, limit=20):
        from models.manager.simulation.llm_twin import EpisodicMemoryEntry
        entries = []
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == EPISODIC_DIFF_KIND:
                d = json.loads(it['memory'])
                entries.append(EpisodicMemoryEntry(
                    session_id=str(d['session_id']),
                    stimulus=str(d['stimulus']),
                    intervention_kind=str(d['intervention_kind']),
                    response_text=str(d['response_text']),
                    clinging_before=float(d['clinging_before']),
                    clinging_after=float(d['observed_clinging_after']),
                    is_real_observation=bool(d.get('is_real_observation', False)),
                ))
        return entries[-limit:]

    def record_intervention_diff(
        self,
        subject,
        *,
        session_id: str,
        stimulus: str,
        intervention_kind: str,
        response_text: str,
        clinging_before: float,
        predicted_clinging_after: float,
        observed_clinging_after: float,
        is_real_observation: bool = False,
    ):
        diff_record, next_belief = _build_diff_and_belief(
            prev_belief=self.belief_state(subject),
            session_id=session_id,
            stimulus=stimulus,
            intervention_kind=intervention_kind,
            response_text=response_text,
            clinging_before=clinging_before,
            predicted_clinging_after=predicted_clinging_after,
            observed_clinging_after=observed_clinging_after,
            is_real_observation=is_real_observation,
        )
        self.m.add(json.dumps(diff_record, sort_keys=True, ensure_ascii=False),
                   user_id=subject, infer=False, metadata={'kind': EPISODIC_DIFF_KIND})
        for it in self._all(subject):
            if (it.get('metadata') or {}).get('kind') == BELIEF_STATE_KIND:
                self.m.delete(it['id'])
        self.m.add(json.dumps(next_belief, sort_keys=True, ensure_ascii=False),
                   user_id=subject, infer=False, metadata={'kind': BELIEF_STATE_KIND})
        return next_belief

    def hydrate_llm_twin(self, subject, *, model_id: str, responder=None, limit: int = 20):
        return _hydrate_twin_object(
            subject=subject,
            model_id=model_id,
            responder=responder,
            profile=self.profile(subject),
            belief=self.belief_state(subject),
            memories=self.episodic_diffs(subject, limit=limit),
        )


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


def _build_diff_and_belief(
    *,
    prev_belief: dict | None,
    session_id: str,
    stimulus: str,
    intervention_kind: str,
    response_text: str,
    clinging_before: float,
    predicted_clinging_after: float,
    observed_clinging_after: float,
    is_real_observation: bool,
) -> tuple[dict, dict]:
    cb = _clamp01(clinging_before)
    pred = _clamp01(predicted_clinging_after)
    obs = _clamp01(observed_clinging_after)
    abs_err = round(abs(pred - obs), 6)

    prev_n = int((prev_belief or {}).get('n_observations', 0))
    prev_real = int((prev_belief or {}).get('n_real_observations', 0))
    prev_mae = float((prev_belief or {}).get('mean_abs_error', 0.0))
    prev_clinging = float((prev_belief or {}).get('clinging_level', cb))
    prev_errors = list((prev_belief or {}).get('recent_errors', []))

    n_obs = prev_n + 1
    n_real = prev_real + (1 if is_real_observation else 0)
    mean_abs_error = round(((prev_mae * prev_n) + abs_err) / n_obs, 6)
    alpha = 0.5 if prev_n == 0 else 0.35
    clinging_level = round(_clamp01((1.0 - alpha) * prev_clinging + alpha * obs), 4)
    # Epistemic uncertainty shrinks as observations accumulate (1 / sqrt(n + 1))
    uncertainty = round(1.0 / ((n_obs + 1) ** 0.5), 4)
    recent_errors = (prev_errors + [abs_err])[-50:]

    diff_record = {
        'session_id': str(session_id),
        'stimulus': str(stimulus)[:500],
        'intervention_kind': str(intervention_kind),
        'response_text': str(response_text)[:500],
        'clinging_before': cb,
        'predicted_clinging_after': pred,
        'observed_clinging_after': obs,
        'abs_error': abs_err,
        'is_real_observation': bool(is_real_observation),
    }
    next_belief = {
        'clinging_level': clinging_level,
        'n_observations': n_obs,
        'n_real_observations': n_real,
        'mean_abs_error': mean_abs_error,
        'uncertainty': uncertainty,
        'last_session_id': str(session_id),
        'recent_errors': recent_errors,
    }
    return diff_record, next_belief


def _hydrate_twin_object(*, subject: str, model_id: str, responder, profile, belief, memories):
    from models.manager.simulation.llm_twin import LLMDigitalTwin

    summary = json.dumps(profile, sort_keys=True, ensure_ascii=False) if profile else ''
    clinging_level = float((belief or {}).get('clinging_level', 0.5))
    errors = [float(e) for e in (belief or {}).get('recent_errors', [])]
    return LLMDigitalTwin(
        twin_id=subject,
        model_id=model_id,
        responder=responder,
        profile_summary=summary,
        clinging_level=clinging_level,
        memories=list(memories),
        prediction_errors=errors,
    )


class LocalTwinMemory:
    """Zero-dependency SQLite-backed twin memory used when mem0/qdrant is unavailable."""

    _shared = {}

    def __init__(self, db_path: str):
        import sqlite3
        import threading
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS twin_items ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "subject TEXT NOT NULL, "
                "kind TEXT NOT NULL, "
                "memory TEXT NOT NULL, "
                "created_at REAL NOT NULL)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_twin_subject_kind "
                "ON twin_items(subject, kind)"
            )
            self._conn.commit()

    @classmethod
    def from_env(cls, base_dir=None):
        d = base_dir or os.environ.get('MANAGER_TWIN_DIR', '/tmp/manager-twin')
        os.makedirs(d, exist_ok=True)
        db_path = os.path.join(d, 'twin.sqlite')
        if db_path not in cls._shared:
            cls._shared[db_path] = cls(db_path)
        return cls._shared[db_path]

    def create(self, subject, answers):
        """Idempotent: replaces this subject's profile memory, so exactly one profile exists."""
        import time
        profile = build_profile(answers)
        text = profile_text(profile)
        with self._lock:
            self._conn.execute(
                "DELETE FROM twin_items WHERE subject = ? AND kind = ?",
                (subject, PROFILE_KIND),
            )
            self._conn.execute(
                "INSERT INTO twin_items(subject, kind, memory, created_at) VALUES (?, ?, ?, ?)",
                (subject, PROFILE_KIND, text, time.time()),
            )
            self._conn.commit()
        return profile

    def profile(self, subject):
        with self._lock:
            row = self._conn.execute(
                "SELECT memory FROM twin_items WHERE subject = ? AND kind = ? ORDER BY id DESC LIMIT 1",
                (subject, PROFILE_KIND),
            ).fetchone()
        if not row:
            return None
        return json.loads(row[0].split('Twin profile: ', 1)[1])

    def habits(self, subject):
        with self._lock:
            row = self._conn.execute(
                "SELECT memory FROM twin_items WHERE subject = ? AND kind = ? ORDER BY id DESC LIMIT 1",
                (subject, HABIT_ONTOLOGY_KIND),
            ).fetchone()
        if not row:
            return []
        try:
            data = json.loads(row[0])
        except (TypeError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def save_habits(self, subject, habits):
        import time
        with self._lock:
            self._conn.execute(
                "DELETE FROM twin_items WHERE subject = ? AND kind = ?",
                (subject, HABIT_ONTOLOGY_KIND),
            )
            self._conn.execute(
                "INSERT INTO twin_items(subject, kind, memory, created_at) VALUES (?, ?, ?, ?)",
                (subject, HABIT_ONTOLOGY_KIND, json.dumps(habits, sort_keys=True, ensure_ascii=False), time.time()),
            )
            self._conn.commit()
        return habits

    def recall(self, subject, query, limit=5):
        with self._lock:
            rows = self._conn.execute(
                "SELECT memory FROM twin_items WHERE subject = ? AND kind NOT IN (?, ?, ?, ?) ORDER BY id DESC LIMIT 200",
                (subject, PROFILE_KIND, EPISODIC_DIFF_KIND, BELIEF_STATE_KIND, HABIT_ONTOLOGY_KIND),
            ).fetchall()
        memories = [r[0] for r in rows]
        if not query or not memories:
            return memories[:limit]
        q_tokens = [t for t in str(query).lower().split() if t]
        scored = []
        for idx, mem in enumerate(memories):
            ml = mem.lower()
            hits = sum(1 for t in q_tokens if t in ml)
            scored.append((hits, -idx, mem))
        scored.sort(reverse=True)
        return [m for _, _, m in scored[:limit]]

    def remember(self, subject, user_message, reply=None):
        """Called only when the user consented to learning."""
        import time
        text = str(user_message)[:500]
        with self._lock:
            self._conn.execute(
                "INSERT INTO twin_items(subject, kind, memory, created_at) VALUES (?, ?, ?, ?)",
                (subject, 'user_said', text, time.time()),
            )
            self._conn.commit()

    def belief_state(self, subject):
        with self._lock:
            row = self._conn.execute(
                "SELECT memory FROM twin_items WHERE subject = ? AND kind = ? ORDER BY id DESC LIMIT 1",
                (subject, BELIEF_STATE_KIND),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def episodic_diffs(self, subject, limit=20):
        from models.manager.simulation.llm_twin import EpisodicMemoryEntry
        with self._lock:
            rows = self._conn.execute(
                "SELECT memory FROM twin_items WHERE subject = ? AND kind = ? ORDER BY id ASC",
                (subject, EPISODIC_DIFF_KIND),
            ).fetchall()
        entries = []
        for (raw,) in rows[-limit:]:
            d = json.loads(raw)
            entries.append(EpisodicMemoryEntry(
                session_id=str(d['session_id']),
                stimulus=str(d['stimulus']),
                intervention_kind=str(d['intervention_kind']),
                response_text=str(d['response_text']),
                clinging_before=float(d['clinging_before']),
                clinging_after=float(d['observed_clinging_after']),
                is_real_observation=bool(d.get('is_real_observation', False)),
            ))
        return entries

    def record_intervention_diff(
        self,
        subject,
        *,
        session_id: str,
        stimulus: str,
        intervention_kind: str,
        response_text: str,
        clinging_before: float,
        predicted_clinging_after: float,
        observed_clinging_after: float,
        is_real_observation: bool = False,
    ):
        import time
        diff_record, next_belief = _build_diff_and_belief(
            prev_belief=self.belief_state(subject),
            session_id=session_id,
            stimulus=stimulus,
            intervention_kind=intervention_kind,
            response_text=response_text,
            clinging_before=clinging_before,
            predicted_clinging_after=predicted_clinging_after,
            observed_clinging_after=observed_clinging_after,
            is_real_observation=is_real_observation,
        )
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO twin_items(subject, kind, memory, created_at) VALUES (?, ?, ?, ?)",
                (subject, EPISODIC_DIFF_KIND, json.dumps(diff_record, sort_keys=True, ensure_ascii=False), now),
            )
            self._conn.execute(
                "DELETE FROM twin_items WHERE subject = ? AND kind = ?",
                (subject, BELIEF_STATE_KIND),
            )
            self._conn.execute(
                "INSERT INTO twin_items(subject, kind, memory, created_at) VALUES (?, ?, ?, ?)",
                (subject, BELIEF_STATE_KIND, json.dumps(next_belief, sort_keys=True, ensure_ascii=False), now),
            )
            self._conn.commit()
        return next_belief

    def hydrate_llm_twin(self, subject, *, model_id: str, responder=None, limit: int = 20):
        return _hydrate_twin_object(
            subject=subject,
            model_id=model_id,
            responder=responder,
            profile=self.profile(subject),
            belief=self.belief_state(subject),
            memories=self.episodic_diffs(subject, limit=limit),
        )

    def stats(self, subject):
        with self._lock:
            total = self._conn.execute(
                "SELECT COUNT(*) FROM twin_items WHERE subject = ?",
                (subject,),
            ).fetchone()[0]
            profiles = self._conn.execute(
                "SELECT COUNT(*) FROM twin_items WHERE subject = ? AND kind = ?",
                (subject, PROFILE_KIND),
            ).fetchone()[0]
        return {'memories': int(total), 'profiles': int(profiles)}

    def delete(self, subject):
        with self._lock:
            self._conn.execute("DELETE FROM twin_items WHERE subject = ?", (subject,))
            self._conn.commit()


import re as _re

_MEM_EMAIL_RE = _re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_MEM_PHONE_RE = _re.compile(
    r'(?<!\d)(?:\+\d{1,3}[\s.-]?\d{1,4}[\s.-]?\d{3,4}[\s.-]?\d{3,4}|\(?\d{2,4}\)?[\s.-]\d{3,4}[\s.-]\d{4})(?!\d)'
)


def _contains_pii(text):
    if not isinstance(text, str):
        return False
    return bool(_MEM_EMAIL_RE.search(text) or _MEM_PHONE_RE.search(text))


def recall_permitted_memories(
    twin,
    subject,
    query,
    *,
    memory_consent,
    limit=5,
    max_chars=200,
):
    """Fail-closed consent-gated long-term memory recall with PII scrubbing.

    Never touches `twin` unless `memory_consent is True`. Drops any recalled snippet
    containing email or phone PII before constructing `context_patch`.
    """
    if memory_consent is not True:
        return {
            'memory_used': False,
            'reason': 'consent_not_granted',
            'profile': None,
            'memories': [],
            'pii_redacted_count': 0,
            'context_patch': {},
        }
    if twin is None:
        return {
            'memory_used': False,
            'reason': 'twin_unavailable',
            'profile': None,
            'memories': [],
            'pii_redacted_count': 0,
            'context_patch': {},
        }

    prof = twin.profile(subject)
    raw_mems = twin.recall(subject, query, limit) or []
    clean_mems = []
    pii_redacted = 0
    for item in raw_mems:
        text = str(item)
        if _contains_pii(text):
            pii_redacted += 1
            continue
        clean_mems.append(text[:max_chars])

    patch = {}
    if prof:
        patch['twin_profile'] = json.dumps(prof, ensure_ascii=False, sort_keys=True)
    if clean_mems:
        patch['twin_memories'] = ' | '.join(clean_mems)

    return {
        'memory_used': bool(patch),
        'reason': 'ok' if patch else 'empty_memory',
        'profile': prof,
        'memories': clean_mems,
        'pii_redacted_count': pii_redacted,
        'context_patch': patch,
    }


def build_memory_ablation_arms(
    base_context,
    *,
    twin,
    subject,
    query,
    memory_consent,
    limit=5,
):
    """Construct paired no-memory vs with-memory context arms for identical-input eval."""
    clean_base = dict(base_context or {})
    clean_base.pop('name', None)
    clean_base.pop('twin_profile', None)
    clean_base.pop('twin_memories', None)

    recalled = recall_permitted_memories(
        twin,
        subject,
        query,
        memory_consent=memory_consent,
        limit=limit,
    )
    with_memory = dict(clean_base)
    if recalled['profile']:
        for k in [k for k in with_memory if k.startswith('b5_') or k in ('risk', 'loss')]:
            with_memory.pop(k, None)
    with_memory.update(recalled['context_patch'])

    return {
        'query': str(query),
        'memory_consent': bool(memory_consent is True),
        'memory_used': recalled['memory_used'],
        'pii_redacted_count': recalled['pii_redacted_count'],
        'no_memory_arm': clean_base,
        'with_memory_arm': with_memory,
    }
