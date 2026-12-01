"""KPH channel configuration. Never use the separate employee database here."""
import logging
import re
import time
import unicodedata
import supabase_client as db

log = logging.getLogger('theo.channels')
_cached = None
_expires = 0.0


def get_settings():
    global _cached, _expires
    if _cached is not None and time.monotonic() < _expires:
        return _cached
    try:
        rows = db.get_client().table('agent_channel_settings').select('*').eq('agent', 'theo').limit(1).execute().data
        if rows:
            _cached, _expires = rows[0], time.monotonic() + 60
            return _cached
    except Exception:
        log.warning('Channel settings unavailable')
    # Do not invent a contact or silently send users back to this channel.
    return {}


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))


def is_recruitment(text):
    text = normalize(text)
    return bool(re.search(r'\b(curriculo|curriculos|curriculum|cv|recrutamento|recrutadora|candidatura|candidatar|candidato|candidatos|processo seletivo|processos seletivos|vaga|vagas|emprego|empregos|contratando|oportunidade de trabalho|trabalhar com voces|trabalhar ai)\b', text))


def recruitment_reply(text):
    if not is_recruitment(text):
        return None
    settings = get_settings()
    phone = settings.get('recruitment_whatsapp_number', '') or ''
    if not settings.get('recruitment_enabled') or not re.fullmatch(r'\+[1-9][0-9]{7,14}', phone) or phone == settings.get('whatsapp_number'):
        return None
    name = settings.get('recruitment_contact_name') or 'Maya'
    return (f'Para vagas, currículos e processos seletivos, fale com {name}, nossa assistente de recrutamento.\n\n'
            f'WhatsApp: {phone}\nhttps://wa.me/{phone[1:]}\n\n'
            'Abra o link e envie sua mensagem ou currículo por lá para continuar o atendimento, inclusive para o Frêneze. '
            'Este canal do Theo continua disponível para dúvidas de RH dos colaboradores.')


def prompt_context():
    settings = get_settings()
    brands = settings.get('brands') or ['HOS', 'Meet & Eat', 'Madonna Cucina', 'Match Point', 'Pipokaê', 'Frêneze', 'Instituto Levvai']
    context = '\n\nMARCAS ATENDIDAS (cadastro vigente): ' + ', '.join(brands) + '.'
    reply = recruitment_reply('recrutamento')
    if reply:
        context += ('\nRECRUTAMENTO E OUTROS CANAIS: quando a intenção for vaga, emprego, currículo ou processo seletivo, '
                    'encaminhe diretamente para o contato oficial abaixo, antes de pedir identificação de colaborador. '
                    'Não afirme que transferiu a conversa ou o arquivo; a pessoa deve abrir o link. '
                    'Dúvidas de admissão, salário, férias e documentos de quem já foi contratado continuam com Theo.\n' + reply)
    return context
