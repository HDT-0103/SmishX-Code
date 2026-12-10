"""Mock HTTP, including trusted provider egress; no real API requests."""
import httpx
import pytest

from llm.providers import LLMAdapter,ProviderConfig,ProviderError
from smishx.security import provider_url,require_live_opt_in


@pytest.mark.parametrize('provider,url',[
    ('groq','http://api.groq.com/openai/v1'),('groq','https://127.0.0.1/openai/v1'),
    ('groq','https://api.groq.com.evil/openai/v1'),('groq','https://token@api.groq.com/openai/v1'),
    ('ollama','http://localhost:11434/v1'),('ollama','http://10.0.0.1:11434/v1'),
    ('ollama','http://127.0.0.1:11434/v1?token=x')])
def test_untrusted_provider_rejected(provider,url):
    with pytest.raises(ValueError):provider_url(provider,url)


def test_live_entrypoint_requires_operator_opt_in(monkeypatch):
    monkeypatch.delenv('SMISHX_ALLOW_LIVE_RETRIEVAL',raising=False)
    with pytest.raises(RuntimeError):require_live_opt_in()


@pytest.mark.mock
def test_groq_egress_is_explicit_and_secret_not_logged(monkeypatch):
    monkeypatch.setattr('llm.providers.check_provider_dns',lambda p,u:None)
    seen=[]
    def handler(request):
        seen.append(request)
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{}'}}],'usage':{}})
    cfg=ProviderConfig(provider='groq',model='openai/gpt-oss-20b',base_url='https://api.groq.com/openai/v1',api_key='secret-fixture')
    adapter=LLMAdapter(cfg,httpx.MockTransport(handler))
    adapter.complete([{'role':'user','content':'http://127.0.0.1/private'}],stage='decision')
    assert str(seen[0].url)=='https://api.groq.com/openai/v1/chat/completions'
    assert 'secret-fixture' not in repr(cfg) and 'secret-fixture' not in repr(adapter.events)
    payload=__import__('json').loads(seen[0].content)
    assert payload['include_reasoning'] is False and 'reasoning_format' not in payload
    adapter.close()


@pytest.mark.mock
def test_timeouts_retries_bounded_and_call_budget():
    def handler(request):raise httpx.ReadTimeout('fixture secret must not escape')
    a=LLMAdapter(ProviderConfig(max_calls=1,max_retries=1),httpx.MockTransport(handler))
    with pytest.raises(ProviderError,match='BUDGET_EXHAUSTED'):a.complete([],stage='decision')
    assert a.calls==1 and 'fixture secret' not in str(a.events)
    a.close()


@pytest.mark.mock
@pytest.mark.parametrize('response,code',[(httpx.Response(302,headers={'Location':'http://127.0.0.1'}),'HTTP_302'),
    (httpx.Response(200,text='not json'),'INVALID_PROVIDER_JSON'),
    (httpx.Response(200,json={'choices':[{'finish_reason':'length','message':{'content':'{}'}}]}),'INCOMPLETE_OUTPUT')])
def test_http_error_json_and_truncation(response,code):
    a=LLMAdapter(ProviderConfig(max_retries=0),httpx.MockTransport(lambda r:response))
    with pytest.raises(ProviderError,match=code):a.complete([],stage='decision')
    a.close()


@pytest.mark.mock
def test_groq_private_dns_is_blocked_before_http(monkeypatch):
    import socket
    monkeypatch.setattr(socket,'getaddrinfo',lambda *a,**k:[(socket.AF_INET,socket.SOCK_STREAM,6,'',('10.0.0.1',443))])
    def forbidden(request):pytest.fail('private DNS must not reach transport')
    cfg=ProviderConfig(provider='groq',model='openai/gpt-oss-20b',base_url='https://api.groq.com/openai/v1',api_key='fixture')
    a=LLMAdapter(cfg,httpx.MockTransport(forbidden))
    with pytest.raises(ProviderError,match='PROVIDER_DNS_BLOCKED'):a.health()
    a.close()


@pytest.mark.mock
def test_budget_is_persisted_before_any_http_request(tmp_path):
    import json
    from smishx.utils import atomic_json
    ledger=tmp_path/'ledger.json'
    def handler(request):
        assert json.loads(ledger.read_text())['calls']==1
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]})
    adapter=LLMAdapter(ProviderConfig(max_calls=1),httpx.MockTransport(handler))
    adapter.on_reserve=lambda calls,tokens:atomic_json(ledger,{'calls':calls,'tokens':tokens})
    adapter.complete([],stage='decision')
    adapter.close()
