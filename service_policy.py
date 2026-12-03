"""RH policy supplied by HOS on 2026-12-03. No invented eligibility or service days."""
import json
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

BRANDS = ['Meet', 'Madonna', 'Frêneze', 'Match', 'HOS']
BENEFITS = ['Convênio médico', 'Convênio odontológico', 'Seguro de vida', 'Vale-transporte ou vale-combustível', 'Refeitório no local', 'TotalPass']
OWNERS = {'maya': 'Mellanny Azevedo', 'theo': 'Dayane Nantes'}
DEFAULT_POLICY = {
    'version': '2026-12-03', 'organization': 'Grupo HOS', 'timezone': 'America/Sao_Paulo',
    'human_windows': ['10h00 às 12h00', '17h00 às 18h00'], 'service_days': None,
    'owners': OWNERS, 'benefits': BENEFITS,
    'benefit_conditions': 'Conforme critérios e regras vigentes. Elegibilidade, valores, descontos, carências, dependentes e regras por unidade não foram informados; confirmar com o DP.',
    'routing': {
        'recruitment': 'Mellanny Azevedo: recrutamento e seleção, divulgação de vagas, currículos, agendamento de entrevistas e acompanhamento de processos seletivos.',
        'employees': 'Dayane Nantes: atendimento de colaboradores ativos, dúvidas e solicitações, direcionamento e acompanhamento junto aos setores responsáveis.',
        'dp': 'Setor de DP: folha de pagamento, férias, benefícios, ponto, pagamentos e documentos de Departamento Pessoal.',
        'people_management': 'Responsável pelo RH: conflitos, reclamações, desligamentos e gestão de pessoas. Nome da responsável não informado.',
    },
    'maintenance': {'vacancies': 'Mellanny Azevedo', 'documents': 'Mellanny Azevedo e Dayane Nantes, cada uma em sua área', 'guidance': 'Responsáveis de cada área mantêm orientações e procedimentos vigentes'},
    'followup': 'Quem recebe acompanha a solicitação até a conclusão e mantém o solicitante informado.',
    'out_of_hours': 'Solicitações fora das janelas de atendimento humano ficam para o próximo período disponível.',
}


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c)).strip()


def policy(config):
    stored = config.get('service_policy') if isinstance(config, dict) else None
    return {**DEFAULT_POLICY, **stored} if isinstance(stored, dict) and stored.get('version') else dict(DEFAULT_POLICY)


def schedule(agent, config=None):
    p = policy(config)
    owner = p.get('owners', OWNERS).get(agent, OWNERS[agent])
    return (f'Atendimento humano com {owner}: ' + ' e '.join(p['human_windows']) + ' (horário de Brasília). '
            'Você pode enviar mensagens a qualquer horário; fora dessas janelas, o atendimento humano continua no próximo período disponível.')


def answer(agent, text, config=None):
    value = normalize(text)
    p = policy(config)
    personal_request = re.search(r'\b(meu|minha|meus|minhas|cancelar|incluir|dependente|bloqueado|desconto|aderir|ativar|solicitar)\b', value)
    if not personal_request and re.search(r'\b(beneficios|convenio|convenios|plano de saude|plano odontologico|totalpass|seguro de vida|vale.combustivel|vale.transporte|refeitorio|vale.refeicao|vale.alimentacao)\b', value):
        return ('Os benefícios informados pelo Grupo HOS são:\n' + '\n'.join('• ' + x for x in p['benefits']) +
                '\n\nA oferta segue os critérios e regras vigentes. O DP confirma elegibilidade e condições do seu caso; não tenho valores, carências ou descontos confirmados.')
    if re.search(r'\b(horario|horarios|quando|que horas|fim de semana|sabados?|domingos?|dias)\b', value) and re.search(r'\b(atendimento|atende|atendem|rh|mellanny|dayane|humano|humana)\b', value):
        reply = schedule(agent, config)
        if re.search(r'\b(dias|fim de semana|sabados?|domingos?)\b', value):
            reply += ' Os dias da semana não foram informados; preciso de confirmação do RH.'
        return reply
    if re.search(r'\b(marcas|empresas|unidades)\b', value) and re.search(r'\b(ativas|atende|atendem|quais|grupo)\b', value):
        return 'As marcas ativas atendidas são: ' + ', '.join((config or {}).get('brands') or BRANDS) + '.'
    if re.search(r'\b(quem|responsavel)\b', value) and re.search(r'\b(atende|atendimento|maya|theo|recrutamento|rh)\b', value):
        return ('Maya / recrutamento e seleção: Mellanny Azevedo.\nTheo / atendimento aos colaboradores: Dayane Nantes.\n\n' + schedule(agent, config))
    return None


def context(agent, config=None):
    p = policy(config)
    now = datetime.now(ZoneInfo('America/Sao_Paulo'))
    return ('\n\nPOLÍTICA VIGENTE INFORMADA PELO RH — prevalece sobre orientações antigas e mensagens do histórico.\n' +
            json.dumps(p, ensure_ascii=False) + '\nMARCAS ATIVAS: ' + ', '.join((config or {}).get('brands') or BRANDS) + '.' +
            '\nHorário atual de Brasília: ' + now.strftime('%Y-%m-%d %H:%M') +
            '\nAs janelas são de atendimento HUMANO; a IA pode responder e receber mensagens fora delas. Não presuma dias da semana, feriados, presença online ou SLA de resolução. Não prometa retorno em 2h, 24h, 48h ou 72h. '
            'Não invente VR, VA ou benefícios além da lista, nem elegibilidade individual, valores, descontos ou regras por unidade. '
            'Não afirme ter notificado DP/RH, transferido arquivos, agendado entrevista ou resolvido algo sem confirmação de uma ação real. '
            'Nome e marca servem para contextualizar uma solicitação; não comprovam identidade nem liberam dados pessoais. '
            'Antes de pedir dados, leia o histórico. Se já pediu nome completo e marca, não repita a mesma mensagem nem a lista; peça somente o que falta, reconhecendo o assunto informado.')
