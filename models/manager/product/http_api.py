"""Mount router at the authenticated proxy's /manager prefix.

authenticate(request) MUST validate the existing app token and return its stable
account subject. No trusting a request-body person ID, no embedded app secret.
"""
import asyncio
from .duet import prepare, delivery
from . import legacy_forecast
import hashlib
import json
import logging
import sqlite3
import time
import hmac
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from .interventions import PUSH_LOCAL_SECONDS, PUSH_REPLY_SECONDS
from .interventions import CHAT_REPLY_SECONDS, ChatBudget, ChatCompanion, InterventionStore, comedy_context, duet_context
from .learning_store import LearningStore
from .practice_store import PracticeStore

log = logging.getLogger(__name__)
CHAT_PERSONALIZATION_SECONDS = 0.95


async def _chat_call(deadline, fn, *args, **kwargs):
    """Bound the wait for a worker even if a blocking operation ignores its timeout."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise asyncio.TimeoutError
    return await asyncio.wait_for(run_in_threadpool(fn, *args, **kwargs), timeout=remaining)


# Safe replies sent with HTTP 200 when the upstream times out or the budget is
# exhausted, so the mascot never stays silent waiting for a reply that will not
# come. Chosen by the script used in the incoming message.
_FALLBACK_JA = 'ここにいるよ。もう少しだけ話してくれる？'
_FALLBACK_EN = "I'm here with you. Tell me a little more?"


def _fallback_reply(message):
    text = message or ''
    if any('\u3040' <= ch <= '\u30ff' or '\u4e00' <= ch <= '\u9fff' for ch in text):
        return _FALLBACK_JA
    return _FALLBACK_EN


def _log_chat(status, started, model, attempts, outcome):
    """One latency/outcome line per /manager/chat request (status, ms, model, attempt)."""
    ms = int((time.monotonic() - started) * 1000)
    log.info('manager_chat status=%s ms=%s model=%s attempt=%s outcome=%s',
             status, ms, model or '-', attempts, outcome)


def _observed_at(body):
    """Epoch seconds for an observation.

    The v13 iOS app (ManagerContract.swift) sends the key `at` as an ISO-8601
    string; older senders send `observed_at` as epoch seconds. Accept both, and
    default to now when neither is present. A missing key must never fall
    through to the LookupError branch below (which means "no such case").
    """
    raw = body.get('observed_at', body.get('at'))
    if raw is None:
        return time.time()
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        text = raw.strip()
        try:
            return float(text)
        except ValueError:
            pass
        try:
            dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('invalid observed_at')
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    raise ValueError('invalid observed_at')


def router(store: InterventionStore, authenticate, pseudonym_key: bytes, authenticate_sender=None,
           companion=None, learning: LearningStore = None, twin=None, habits=None, ui_copy=None, elder=None):
    if len(pseudonym_key) < 32:
        raise ValueError('server pseudonym key must contain at least 32 bytes')
    api = APIRouter(prefix='/manager')

    async def subject(request):
        account = await authenticate(request)
        if not account:
            raise HTTPException(401, 'authentication required')
        return hmac.new(pseudonym_key, str(account).encode(), hashlib.sha256).hexdigest()

    @api.post('/decisions')
    async def decide(request: Request):
        owner = await subject(request)
        try:
            body = await request.json()
            # Sync model/database work must not block the gateway event loop.
            from starlette.concurrency import run_in_threadpool
            return await run_in_threadpool(store.decide, owner, body['delivery_id'], body['context'])
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid decision or model output')
        except PermissionError:
            raise HTTPException(410, 'subject deleted')
        except OSError:
            raise HTTPException(503, 'generation unavailable')

    @api.post('/push-decisions')
    async def push_decisions(request: Request):
        # Separate trusted service identity; app tokens cannot select other users.
        if authenticate_sender is None or not await authenticate_sender(request):
            raise HTTPException(401, 'sender authentication required')
        try:
            body = await request.json()
            items = body['decisions']
            if not isinstance(items, list) or not 1 <= len(items) <= 100:
                raise ValueError('invalid batch')
            results = []
            for item in items:
                if not isinstance(item['subject'], str) or not item['subject']:
                    raise ValueError('invalid subject')
                owner = hmac.new(pseudonym_key, item['subject'].encode(), hashlib.sha256).hexdigest()
                deadline = time.monotonic() + PUSH_REPLY_SECONDS
                results.append(await _chat_call(deadline, store.decide_push, owner,
                    item['delivery_id'], item['context'], item['push_state'],
                    push_deadline=deadline - PUSH_LOCAL_SECONDS))
            return {'decisions': results}
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid push decision or model output')
        except PermissionError:
            raise HTTPException(410, 'subject deleted')
        except (OSError, asyncio.TimeoutError, sqlite3.OperationalError):
            raise HTTPException(503, 'generation unavailable')

    @api.post('/push-observations')
    async def push_observations(request: Request):
        # Sender-side outcome (APNs accepted the push). Same trust as /push-decisions.
        if authenticate_sender is None or not await authenticate_sender(request):
            raise HTTPException(401, 'sender authentication required')
        try:
            body = await request.json()
            if not isinstance(body['subject'], str) or not body['subject']:
                raise ValueError('invalid subject')
            if body['event'] != 'notification_delivered':
                raise ValueError('sender may only report notification_delivered')
            owner = hmac.new(pseudonym_key, body['subject'].encode(), hashlib.sha256).hexdigest()
            from starlette.concurrency import run_in_threadpool
            return await run_in_threadpool(store.observe, owner, body['delivery_id'],
                                           body['event'], _observed_at(body), origin='sender')
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid observation')
        except LookupError:
            raise HTTPException(409, 'sender assignment missing')

    @api.post('/chat')
    async def chat(request: Request):
        started = time.monotonic()
        owner = await subject(request)
        if companion is None:
            _log_chat(503, started, None, 0, 'no_companion')
            raise HTTPException(503, 'chat generation unavailable')
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError('invalid message')
            deadline = time.monotonic() + CHAT_REPLY_SECONDS
            if 'duet_style' in body:
                raise ValueError('duet style belongs in context')
            context = body.get('context')
            if not isinstance(context, dict):
                context = {}
            context.pop('name', None)  # contract: no PII reaches the generator
            plan = prepare(body, context, duet_context(context))
            if plan is not None:
                message, duet, typed = plan
            else:
                duet = None
                message = str(body['message'])[:2000]
                if not message.strip():
                    raise ValueError('empty message')
            comedy = comedy_context(context)
            legacy_style = (legacy_forecast.style_for(context, comedy)
                            if duet is None and isinstance(companion, ChatCompanion) else None)
            memory_permitted = (
                body.get('use_memory') is not False
                and body.get('memory_consent') is not False
            )
            if duet is not None:
                context = duet
            elif comedy is not None:
                context = dict(comedy)
            elif twin is not None and memory_permitted:
                lookup_end = min(deadline, time.monotonic() + CHAT_PERSONALIZATION_SECONDS)
                try:
                    prof = await _chat_call(lookup_end, twin.profile, owner)
                    if prof:
                        for k in [k for k in context if k.startswith('b5_') or k in ('risk', 'loss')]:
                            context.pop(k)
                        context['twin_profile'] = json.dumps(prof, ensure_ascii=False, sort_keys=True)
                    mems = await _chat_call(lookup_end, twin.recall, owner, message, 5)
                    if mems:
                        context['twin_memories'] = ' | '.join(m[:200] for m in mems)
                except Exception:
                    pass  # twin recall never blocks the reply
            # ChatCompanion.reply reports attempts/outcome without raising; a plain
            # callable companion keeps the old string-or-OSError contract.
            reply_fn = getattr(companion, 'reply', None)
            budget = ChatBudget(deadline) if isinstance(companion, ChatCompanion) else None
            try:
                if reply_fn is not None:
                    kwargs = {'budget': budget} if budget is not None else {}
                    if legacy_style is not None:
                        kwargs['legacy_style'] = legacy_style
                    result = await _chat_call(deadline, reply_fn, message, context, **kwargs)
                    reply = result.get('reply')
                    attempts = result.get('attempts', 0)
                else:
                    attempts = 1
                    reply = await _chat_call(deadline, companion, message, context)
            except (OSError, asyncio.TimeoutError):
                reply = None
                attempts = budget.attempts if budget is not None else 1
            model = getattr(companion, 'model', 'manager-chat')
            if duet is not None:
                decision = delivery(reply, duet['duet_style'], typed, model, duet['duet_scene'])
                if decision:
                    _log_chat(200, started, model, attempts, 'ok')
                    return decision
                reply = None
            if legacy_style is not None:
                reply, receipt = legacy_forecast.resolve(reply, legacy_style, context['lang'])
                if receipt:
                    _log_chat(200, started, model, attempts, 'legacy_pass_receipt')
                    return {'reply': reply, 'backend': model}
            if reply is not None:
                # A comedy request is neither a delivery reaction nor a learning sample.
                reply_to = body.get('reply_to_delivery_id') if comedy is None else None
                learn = comedy is None and body.get('learning_consent') is True
                if isinstance(reply_to, str) and reply_to:
                    try:  # reaction label source; never records the message body, never blocks the reply
                        await _chat_call(deadline, store.observe, owner, reply_to, 'responded', time.time())
                    except Exception:
                        pass
                if twin is not None and learn:
                    try:
                        await _chat_call(deadline, twin.remember, owner, message, reply)
                    except Exception:
                        pass
                # Consent-gated learning store: only explicit learning_consent=true.
                # Masking failure stores nothing (fail closed); errors never block the reply.
                if learning is not None and learn:
                    try:
                        await _chat_call(deadline, learning.append, owner, message, reply,
                                         sorted(context.keys()), time.time())
                    except Exception:
                        pass
                _log_chat(200, started, model, attempts, 'ok')
                return {'reply': reply, 'backend': model}
            # Upstream failed or the budget ran out: answer now with a safe fallback
            # and HTTP 200 instead of a 503, so the mascot never stays silent.
            _log_chat(200, started, model, attempts, 'fallback')
            return {'reply': _fallback_reply(message), 'backend': model, 'degraded': True}
        except (ValueError, KeyError, TypeError):
            _log_chat(422, started, getattr(companion, 'model', None), 0, 'invalid')
            raise HTTPException(422, 'invalid chat request')

    def _habits_list(owner):
        return habits.list(owner) if habits is not None else (twin.habits(owner) if twin is not None else [])

    @api.post('/twin')
    async def twin_create(request: Request):
        owner = await subject(request)
        if twin is None and habits is None:
            raise HTTPException(503, 'twin memory unavailable')
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError('body')
            from starlette.concurrency import run_in_threadpool
            # Chat and profile access do not authorize secondary inference.
            if 'habit_signals' in body:
                raise HTTPException(403, 'habit inference requires separate consent')
            answers = body.get('answers')
            if twin is None:
                raise HTTPException(503, 'twin memory unavailable')
            if not isinstance(answers, dict) or len(answers) > 60:
                raise ValueError('answers')
            answers = {str(k)[:40]: v for k, v in answers.items()
                       if isinstance(v, (str, int, float)) and k != 'name'}
            profile = await run_in_threadpool(twin.create, owner, answers)
            return {'profile': profile,
                    'habits': await run_in_threadpool(_habits_list, owner),
                    **await run_in_threadpool(twin.stats, owner)}
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid twin answers')

    @api.get('/twin')
    async def twin_get(request: Request):
        owner = await subject(request)
        if twin is None and habits is None:
            raise HTTPException(503, 'twin memory unavailable')
        from starlette.concurrency import run_in_threadpool
        listed = await run_in_threadpool(_habits_list, owner)
        if twin is None:
            return {'profile': None, 'habits': listed}
        return {'profile': await run_in_threadpool(twin.profile, owner),
                'habits': listed,
                **await run_in_threadpool(twin.stats, owner)}

    @api.post('/ui-copy')
    async def ui_copy_route(request: Request):
        await subject(request)
        if ui_copy is None:
            raise HTTPException(503, 'ui copy unavailable')
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError('body')
            from .ui_copy import clean_intents, clean_locale
            locale = clean_locale(body.get('locale'))
            intents = clean_intents(body.get('intents'))
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid ui copy request')
        from starlette.concurrency import run_in_threadpool
        strings = await run_in_threadpool(ui_copy.strings, locale, intents)
        if strings is None:
            raise HTTPException(503, 'ui copy generation unavailable')
        return {'locale': locale, 'strings': strings, 'model': ui_copy.model}

    @api.post('/elder-plan')
    async def elder_plan(request: Request):
        owner = await subject(request)
        if elder is None or store is None:
            raise HTTPException(503, 'elder unavailable')

        def require_active():
            if store.is_deleted(owner):
                raise HTTPException(410, 'subject deleted')

        from .elder_plan import PlanRefused
        kind, step = 'unknown', 'request'
        try:
            body = await request.json()
            if isinstance(body, dict):
                kind = 'weekly' if 'week' in body else 'daily'
            step = 'other'
            return await run_in_threadpool(elder, owner, body, require_active=require_active)
        except (ValueError, KeyError, TypeError) as error:
            if isinstance(error, PlanRefused) and error.step in (
                    'request', 'stored', 'generation', 'local_day', 'reservation'):
                step = error.step
            logging.getLogger('uvicorn.error').info('manager_elder_plan status=422 kind=%s stage=%s', kind, step)
            raise HTTPException(422, 'no plan')
        except (OSError, sqlite3.Error):
            raise HTTPException(503, 'elder unavailable')

    @api.get('/elder-plan/{plan_id}/voice')
    async def elder_plan_voice(plan_id: str, request: Request):
        owner = await subject(request)
        if elder is None or store is None:
            raise HTTPException(503, 'elder unavailable')
        from fastapi.responses import Response
        from .elder_plan import _valid_id
        if not _valid_id(plan_id):
            raise HTTPException(422, 'invalid plan id')
        if await run_in_threadpool(store.is_deleted, owner):
            raise HTTPException(410, 'subject deleted')
        audio = await run_in_threadpool(elder.get_voice, owner, plan_id)
        if audio:
            return Response(
                content=audio,
                media_type='audio/mp4',
                headers={'Cache-Control': 'private, no-store'},
            )
        if elder.is_voice_pending(owner, plan_id):
            return Response(status_code=202)
        raise HTTPException(404, 'voice unavailable')

    @api.post('/practice')
    async def practice_record(request: Request):
        # notice / sit / good / precepts daily numbers from the app.
        # Stored server-side so personalisation and Manager learning can
        # use them (owner directive 2027-01-02); numbers only, no free text.
        owner = await subject(request)
        try:
            body = await request.json()
            store_practice = PracticeStore(str(store.path) + '.practice.sqlite')
            return await run_in_threadpool(store_practice.upsert, owner, body)
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid practice record')
        except (OSError, sqlite3.Error):
            raise HTTPException(503, 'practice store unavailable')

    @api.get('/practice')
    async def practice_summary(request: Request):
        owner = await subject(request)
        store_practice = PracticeStore(str(store.path) + '.practice.sqlite')
        return await run_in_threadpool(store_practice.summary, owner)

    @api.post('/observations')
    async def observe(request: Request):
        owner = await subject(request)
        try:
            body = await request.json()
            observed_at = _observed_at(body)
            return store.observe(owner, body['delivery_id'], body['event'], observed_at)
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid observation')
        except LookupError:
            raise HTTPException(409, 'sender assignment pending')

    @api.post('/decision-records')
    async def decision_records(request: Request):
        owner = await subject(request)
        from .decision_records import ingest
        from starlette.concurrency import run_in_threadpool
        try:
            return await run_in_threadpool(
                ingest, str(store.path) + '.decision-records.jsonl', owner, await request.json())
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid decision record')

    @api.get('/decision-records/summary')
    async def decision_records_summary(request: Request):
        await subject(request)
        from .decision_records import summarize
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(
            summarize, str(store.path) + '.decision-records.jsonl')

    @api.post('/learning/delete')
    async def learning_delete(request: Request):
        owner = await subject(request)
        try:
            from .habits import erase_habits
            for backend in (learning, twin):
                if backend is not None:
                    await run_in_threadpool(backend.delete, owner)
            await run_in_threadpool(erase_habits, habits, store.path, owner)
        except (OSError, sqlite3.Error):
            raise HTTPException(503, 'erasure incomplete')
        return {'deleted': True}

    @api.delete('/evidence')
    async def delete(request: Request):
        owner = await subject(request)
        from .elder_plan import erase_plan
        await run_in_threadpool(store.delete, owner)
        await run_in_threadpool(erase_plan, elder, store.path, owner)
        await run_in_threadpool(
            PracticeStore(str(store.path) + '.practice.sqlite').delete, owner)
        return {'deleted': True}

    return api


def create_app(path, pseudonym_key, service_token, generator=None, sender_token=None,
               selector=None, selector_daily_cap_usd=0.0, companion=None, twin=None, habits=None,
               ui_copy=None, elder=None):
    """Private product service. Only the authenticated proxy supplies subjects.

    With a generator configured, decisions are generated per person at
    decision time by that LLM engine. Without one, the service stays in
    the honest prior mode: decisions fail closed with explicit labelling.
    """
    from fastapi import FastAPI
    from models.manager.api.server import PRIOR_P_TREATED, PRIOR_P_CONTROL
    if not service_token:
        raise ValueError('service token required')

    async def authenticate(request):
        authorization = request.headers.get('authorization', '')
        if not hmac.compare_digest(authorization, 'Bearer ' + service_token):
            raise HTTPException(401, 'authentication required')
        return request.headers.get('x-manager-subject')

    async def authenticate_sender(request):
        if not sender_token:
            return False
        authorization = request.headers.get('authorization', '')
        return hmac.compare_digest(authorization, 'Bearer ' + sender_token)

    def prior(context):
        raise HTTPException(503, detail={
            'backend': 'prior', 'error': 'text_generation_unavailable',
            'p_visit_treated': PRIOR_P_TREATED, 'p_visit_control': PRIOR_P_CONTROL,
        })

    app = FastAPI()
    app.include_router(router(InterventionStore(path, generator or prior,
                                                selector=selector,
                                                selector_daily_cap_usd=selector_daily_cap_usd),
                              authenticate, pseudonym_key,
                              authenticate_sender=authenticate_sender if sender_token else None,
                              companion=companion, twin=twin, habits=habits,
                              ui_copy=ui_copy, elder=elder,
                              learning=LearningStore(str(path) + '.learning.jsonl')))

    @app.get('/manager/health')
    async def health(request: Request):
        if not await authenticate(request):
            raise HTTPException(401, 'authentication required')
        twin_meta = {
            'twin_available': twin is not None,
            'twin_backend': type(twin).__name__ if twin is not None else None,
        }
        if generator is None:
            return {'status': 'ok', 'default_backend': 'prior', 'generation_available': False, **twin_meta}
        out = {'status': 'ok', 'default_backend': 'manager-v1', 'generation_available': True,
               'generator_model': getattr(generator, 'model', 'manager-v1'), **twin_meta}
        if selector is not None:
            out['selector_model'] = getattr(selector, 'model', 'jev')
            out['selector_daily_cap_usd'] = selector_daily_cap_usd
        return out

    return app


def _twin_from_env():
    import os
    mode = os.environ.get('MANAGER_TWIN_ENABLED', '1')
    if mode == '0':
        return None
    from .twin_memory import LocalTwinMemory, TwinMemory
    if mode == '1':
        try:
            return TwinMemory.from_env()
        except Exception:
            pass
    return LocalTwinMemory.from_env()


def app_from_env():
    import os
    generator = None
    base_url = os.environ.get('MANAGER_LLM_BASE_URL', 'https://openrouter.ai/api/v1')
    model = os.environ.get('MANAGER_LLM_MODEL', 'deepseek/deepseek-v4.1-flash-1017')
    key = os.environ.get('MANAGER_LLM_API_KEY')
    if not key and base_url.rstrip('/') == 'https://openrouter.ai/api/v1':
        key = os.environ.get('OPENROUTER_API_KEY')
    # A missing existing credit/key remains unavailable; never use another paid account.
    if key or (os.environ.get('MANAGER_LLM_BASE_URL') and os.environ.get('MANAGER_LLM_MODEL')):
        from .interventions import ChatLLMGenerator
        generator = ChatLLMGenerator(base_url, model, api_key=key)
    # Typed candidate selection (Jev via the OpenRouter Decisions API) sits on
    # top of generation. It never replaces the generator and never runs
    # without one; any failure or the daily cost cap falls back to the
    # in-house weighted draw. MANAGER_JEV_ENABLED=0 disables it.
    selector = None
    cap = float(os.environ.get('MANAGER_JEV_DAILY_CAP_USD', '0.10'))
    jev_key = os.environ.get('MANAGER_JEV_API_KEY') or os.environ.get('OPENROUTER_API_KEY')
    if generator is not None and jev_key and os.environ.get('MANAGER_JEV_ENABLED', '1') != '0':
        from .interventions import JevSelector
        selector = JevSelector(os.environ.get('MANAGER_JEV_BASE_URL',
                                              'https://openrouter.ai/api/alpha/decisions'),
                               os.environ.get('MANAGER_JEV_MODEL', 'typesafe/jev-1.13'),
                               api_key=jev_key)
    # One-to-one chat replies (/manager/chat) reuse the same LLM endpoint and
    # key. MANAGER_CHAT_MODEL overrides the model; defaults to the generator's.
    companion = None
    habits = None
    ui_copy = None
    if key:
        from .interventions import ChatCompanion
        chat_model = os.environ.get('MANAGER_CHAT_MODEL', model)
        companion = ChatCompanion(base_url, chat_model, api_key=key)
        from .habits import HabitInference, HabitStore
        habits = HabitInference(base_url, chat_model, api_key=key,
                                store=HabitStore(os.environ['MANAGER_STORE_PATH'] + '.habits.sqlite'))
        from .ui_copy import UICopyGenerator
        ui_copy = UICopyGenerator(base_url, chat_model, api_key=key)
    from .elder_plan import from_env
    return create_app(os.environ['MANAGER_STORE_PATH'],
                      os.environ['MANAGER_PSEUDONYM_KEY'].encode(),
                      os.environ['MANAGER_SERVICE_TOKEN'],
                      generator=generator,
                      sender_token=os.environ.get('MANAGER_SENDER_TOKEN'),
                      selector=selector,
                      selector_daily_cap_usd=cap,
                      companion=companion,
                      twin=_twin_from_env(),
                      habits=habits,
                      ui_copy=ui_copy,
                      elder=from_env(os.environ, os.environ['MANAGER_STORE_PATH'] + '.elder.sqlite', key))
