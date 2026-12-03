import pytest
import service_policy as p

@pytest.mark.parametrize('agent', ['maya', 'theo'])
def test_approved_benefits_and_human_hours(agent):
    reply = p.answer(agent, 'Quais benefícios são oferecidos?')
    assert all(x in reply for x in p.BENEFITS)
    assert 'Vale-refeição' not in reply and 'Vale-alimentação' not in reply
    hours = p.answer(agent, 'Qual o horário de atendimento do RH aos sábados?')
    assert '10h00 às 12h00' in hours and '17h00 às 18h00' in hours
    assert p.OWNERS[agent] in hours and 'dias da semana não foram informados' in hours
    assert 'próximo período disponível' in hours

@pytest.mark.parametrize('text', ['Quero cancelar meu convênio', 'TotalPass bloqueado', 'Como incluir dependente no plano de saúde?', 'Preciso do meu vale-transporte'])
def test_personal_requests_continue_to_case_handling(text):
    assert p.answer('theo', text) is None

def test_active_brands_and_owners():
    assert p.BRANDS == ['Meet', 'Madonna', 'Frêneze', 'Match', 'HOS']
    reply = p.answer('theo', 'Quais marcas são atendidas?')
    assert all(b in reply for b in p.BRANDS)
    assert 'Pipokaê' not in reply and 'Levvai' not in reply
    assert all(owner in p.answer('theo', 'Quem é responsável pelo atendimento?') for owner in p.OWNERS.values())

def test_context_does_not_invent_sla_and_respects_existing_identification():
    context = p.context('theo')
    assert 'não repita a mesma mensagem' in context
    assert 'não comprovam identidade' in context
    assert 'Não presuma dias da semana' in context
    assert p.policy({})['service_days'] is None

def test_greeting_does_not_request_identity_or_use_model(monkeypatch):
    import claude_client, channel_settings
    from unittest.mock import Mock
    monkeypatch.setattr(channel_settings, 'get_settings', lambda: {})
    model = Mock(side_effect=AssertionError('No model or identity lookup for a greeting'))
    monkeypatch.setattr(claude_client._anthropic.messages, 'create', model)
    reply, usage = claude_client.process_message('+10000000000', [], 'Boa tarde!')
    assert 'Como posso ajudar?' in reply and 'nome' not in reply
    assert usage == {'input_tokens': 0, 'output_tokens': 0}
    model.assert_not_called()
