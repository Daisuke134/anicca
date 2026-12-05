"""Mount router at the authenticated proxy's /manager prefix.

authenticate(request) MUST validate the existing app token and return its stable
account subject. No trusting a request-body person ID, no embedded app secret.
"""
import hashlib
import time
import hmac
from fastapi import APIRouter, HTTPException, Request
from .interventions import InterventionStore
from .learning_store import LearningStore


def router(store: InterventionStore, authenticate, pseudonym_key: bytes, authenticate_sender=None,
           companion=None, learning: LearningStore = None):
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
            from starlette.concurrency import run_in_threadpool
            results = []
            for item in items:
                if not isinstance(item['subject'], str) or not item['subject']:
                    raise ValueError('invalid subject')
                owner = hmac.new(pseudonym_key, item['subject'].encode(), hashlib.sha256).hexdigest()
                results.append(await run_in_threadpool(store.decide_push, owner,
                    item['delivery_id'], item['context'], item['push_state']))
            return {'decisions': results}
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid push decision or model output')
        except PermissionError:
            raise HTTPException(410, 'subject deleted')
        except OSError:
            raise HTTPException(503, 'generation unavailable')

    @api.post('/chat')
    async def chat(request: Request):
        owner = await subject(request)
        if companion is None:
            raise HTTPException(503, 'chat generation unavailable')
        try:
            body = await request.json()
            message = str(body['message'])[:2000]
            if not message.strip():
                raise ValueError('empty message')
            context = body.get('context')
            if not isinstance(context, dict):
                context = {}
            context.pop('name', None)  # contract: no PII reaches the generator
            from starlette.concurrency import run_in_threadpool
            reply = await run_in_threadpool(companion, message, context)
            reply_to = body.get('reply_to_delivery_id')
            if isinstance(reply_to, str) and reply_to:
                try:  # reaction label source; never records the message body, never blocks the reply
                    store.observe(owner, reply_to, 'responded', time.time())
                except (LookupError, ValueError):
                    pass
            # Consent-gated learning store: only explicit learning_consent=true.
            # Masking failure stores nothing (fail closed); errors never block the reply.
            if learning is not None and body.get('learning_consent') is True:
                try:
                    await run_in_threadpool(learning.append, owner, message, reply,
                                            sorted(context.keys()), time.time())
                except Exception:
                    pass
            return {'reply': reply, 'backend': getattr(companion, 'model', 'manager-chat')}
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid chat request')
        except OSError:
            raise HTTPException(503, 'chat generation unavailable')

    @api.post('/observations')
    async def observe(request: Request):
        owner = await subject(request)
        try:
            body = await request.json()
            return store.observe(owner, body['delivery_id'], body['event'], body['observed_at'])
        except LookupError:
            raise HTTPException(409, 'sender assignment pending')
        except (ValueError, KeyError, TypeError):
            raise HTTPException(422, 'invalid observation')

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

    @api.post('/learning/delete')
    async def learning_delete(request: Request):
        owner = await subject(request)
        if learning is not None:
            from starlette.concurrency import run_in_threadpool
            await run_in_threadpool(learning.delete, owner)
        return {'deleted': True}

    @api.delete('/evidence')
    async def delete(request: Request):
        store.delete(await subject(request))
        return {'deleted': True}

    return api


def create_app(path, pseudonym_key, service_token, generator=None, sender_token=None,
               selector=None, selector_daily_cap_usd=0.0, companion=None):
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
                              companion=companion,
                              learning=LearningStore(str(path) + '.learning.jsonl')))

    @app.get('/manager/health')
    async def health(request: Request):
        if not await authenticate(request):
            raise HTTPException(401, 'authentication required')
        if generator is None:
            return {'status': 'ok', 'default_backend': 'prior', 'generation_available': False}
        out = {'status': 'ok', 'default_backend': 'manager-v1', 'generation_available': True,
               'generator_model': getattr(generator, 'model', 'manager-v1')}
        if selector is not None:
            out['selector_model'] = getattr(selector, 'model', 'jev')
            out['selector_daily_cap_usd'] = selector_daily_cap_usd
        return out

    return app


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
    if key:
        from .interventions import ChatCompanion
        companion = ChatCompanion(base_url, os.environ.get('MANAGER_CHAT_MODEL', model),
                                  api_key=key)
    return create_app(os.environ['MANAGER_STORE_PATH'],
                      os.environ['MANAGER_PSEUDONYM_KEY'].encode(),
                      os.environ['MANAGER_SERVICE_TOKEN'],
                      generator=generator,
                      sender_token=os.environ.get('MANAGER_SENDER_TOKEN'),
                      selector=selector,
                      selector_daily_cap_usd=cap,
                      companion=companion)
