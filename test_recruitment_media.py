import os
from unittest.mock import Mock
import pytest
os.environ.setdefault('ANTHROPIC_API_KEY', 'test-only')
import channel_settings
import claude_client
import main
from fastapi.testclient import TestClient

SETTINGS = {'whatsapp_number': '+5511945133651', 'recruitment_enabled': True,
            'recruitment_contact_name': 'Maya', 'recruitment_whatsapp_number': '+5511945035921',
            'brands': ['Meet & Eat', 'Frêneze']}


@pytest.mark.parametrize('text', ['Estão contratando?', 'Segue em anexo o meu currículo', 'Quero uma vaga no Frêneze', 'Como envio meu CV?', 'Quero participar do processo seletivo', 'Qual o contato de recrutamento?'])
def test_recruitment_routes_to_verified_maya_before_model(monkeypatch, text):
    monkeypatch.setattr(channel_settings, 'get_settings', lambda: SETTINGS)
    provider = Mock(side_effect=AssertionError('Recruitment must not invoke employee identification or AI'))
    monkeypatch.setattr(claude_client._anthropic.messages, 'create', provider)
    reply, usage = claude_client.process_message('+10000000000', [], text)
    assert 'https://wa.me/5511945035921' in reply and 'Frêneze' in reply
    assert '+5511945133651' not in reply
    assert usage == {'input_tokens': 0, 'output_tokens': 0}
    provider.assert_not_called()


@pytest.mark.parametrize('text', ['Quero meu holerite', 'Preciso enviar atestado', 'Já fui contratado e preciso entregar documentos', 'Quero consultar banco de horas', 'Trabalho no Frêneze, quando são minhas férias?'])
def test_internal_hr_is_not_redirected(monkeypatch, text):
    monkeypatch.setattr(channel_settings, 'get_settings', lambda: SETTINGS)
    assert channel_settings.recruitment_reply(text) is None


def test_invalid_disabled_or_looping_contact_is_not_disclosed(monkeypatch):
    for value in [{}, {**SETTINGS, 'recruitment_enabled': False}, {**SETTINGS, 'recruitment_whatsapp_number': SETTINGS['whatsapp_number']}, {**SETTINGS, 'recruitment_whatsapp_number': 'javascript:bad'}]:
        monkeypatch.setattr(channel_settings, 'get_settings', lambda: value)
        assert channel_settings.recruitment_reply('currículo') is None


def test_prompt_includes_freneze_and_real_contact(monkeypatch):
    monkeypatch.setattr(channel_settings, 'get_settings', lambda: SETTINGS)
    context = channel_settings.prompt_context()
    assert 'Frêneze' in context and '5511945035921' in context
    assert 'Não afirme que transferiu' in context


@pytest.mark.parametrize('assumed', [False, True])
def test_media_without_caption_is_saved_even_during_human_takeover(monkeypatch, assumed):
    monkeypatch.setattr(main.security, 'validate_twilio', Mock())
    monkeypatch.setattr(main.security, 'claim_message', Mock(return_value=True))
    monkeypatch.setattr(main.security, 'is_assumed', Mock(return_value=assumed))
    monkeypatch.setattr(main.db, 'get_client', Mock())
    monkeypatch.setattr(main.conversation, 'get_history', Mock(return_value=[]))
    append = Mock()
    monkeypatch.setattr(main.conversation, 'append_message', append)
    monkeypatch.setattr(main.db, 'save_metric', Mock())
    monkeypatch.setattr(main.instrumentation, 'log_turn', Mock(return_value={}))
    provider = Mock(side_effect=AssertionError('Do not claim to read a file with the language model'))
    monkeypatch.setattr(main.claude_client, 'process_message', provider)
    response = TestClient(main.app).post('/webhook', data={'From': 'whatsapp:+10000000000', 'Body': '', 'NumMedia': '1', 'MediaContentType0': 'application/pdf', 'MessageSid': 'SM' + 'a' * 32})
    assert response.status_code == 200
    args = append.call_args_list[0]
    assert args.args[1:] == ('user', '[Anexo recebido]')
    assert args.kwargs['attachments'] == [{'index': 0, 'content_type': 'application/pdf'}]
    assert args.kwargs['message_sid'] == 'SM' + 'a' * 32
    assert ('<Message>' in response.text) is not assumed
    provider.assert_not_called()


def test_duplicate_media_webhook_does_not_save_or_answer_twice(monkeypatch):
    monkeypatch.setattr(main.security, 'validate_twilio', Mock())
    monkeypatch.setattr(main.security, 'claim_message', Mock(return_value=False))
    monkeypatch.setattr(main.db, 'get_client', Mock())
    append = Mock(); monkeypatch.setattr(main.conversation, 'append_message', append)
    response = TestClient(main.app).post('/webhook', data={'From': 'whatsapp:+10000000000', 'NumMedia': '1', 'MessageSid': 'SM' + 'a' * 32})
    assert '<Message>' not in response.text
    append.assert_not_called()


def test_operator_send_uses_theo_number_from_channel_config(monkeypatch):
    monkeypatch.setattr(main.security, 'require_api_key', Mock())
    monkeypatch.setattr(main.channel_settings, 'get_settings', lambda: SETTINGS)
    monkeypatch.setattr(main.conversation, 'append_message', Mock())
    monkeypatch.setattr(main.db, 'get_client', Mock())
    twilio = Mock(); monkeypatch.setattr(main, 'get_twilio', lambda: twilio)
    response = TestClient(main.app).post('/send', json={'phone': '+10000000000', 'message': 'Teste sintético'})
    assert response.json()['ok']
    assert twilio.messages.create.call_args.kwargs['from_'] == 'whatsapp:+5511945133651'
