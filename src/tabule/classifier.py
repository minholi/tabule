from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .decisions import ChoiceAnswer

MIN_CHOICES = 2


@dataclass(frozen=True)
class ChoiceSet:
    values: list[str]
    items: list[dict[str, str]]
    ignored: list[str] = field(default_factory=list)


def build_choices(remote_values: list[str], descriptions: Mapping[str, str]) -> ChoiceSet:
    """Cruza as opções do Chatwoot com as descrições do YAML.

    O YAML é a lista de opções que a IA pode escolher. Opções que existem no
    Chatwoot mas não têm descrição no YAML ficam em `ignored` e não são
    enviadas à Decisions.
    """
    usable: list[str] = []
    ignored: list[str] = []
    for value in remote_values:
        if str(descriptions.get(value) or "").strip():
            usable.append(value)
        else:
            ignored.append(value)
    return ChoiceSet(
        values=usable,
        items=[{"value": value, "description": str(descriptions[value]).strip()} for value in usable],
        ignored=ignored,
    )


def build_instructions(context: str, *, excluded: Sequence[str] = ()) -> str:
    text = (
        "Você classifica conversas de atendimento que já foram encerradas. "
        f"Contexto do atendimento: {context} "
        "Escolha a única opção que descreve melhor o desfecho da conversa, seguindo a descrição de cada opção. "
        "Baseie-se somente no conteúdo da transcrição. "
        "Mensagens marcadas como 'Modelo enviado' são abordagens automáticas da equipe; "
        "'Nota interna' são anotações feitas pelos atendentes. Não invente informações."
    )
    if excluded:
        names = "; ".join(excluded)
        text += (
            f" As opções a seguir existem no campo, mas estão fora de uso: {names}. "
            "Não escolha nenhuma delas; se o desfecho da conversa se encaixar apenas em uma opção fora de uso, "
            "recuse a classificação."
        )
    return text


@dataclass(frozen=True)
class Outcome:
    action: str
    choice: str | None
    confidence: float | None
    probabilities: list[dict[str, Any]] = field(default_factory=list)
    reason: str = ""


def decide(answer: ChoiceAnswer, *, valid_values: list[str], threshold: float) -> Outcome:
    if answer.refused:
        return Outcome("review", None, None, [], "modelo recusou a classificação")
    if answer.choice not in valid_values:
        return Outcome("review", answer.choice, answer.confidence, answer.probabilities, "opção fora da lista do Chatwoot")
    if answer.confidence is None or answer.confidence < threshold:
        return Outcome("review", answer.choice, answer.confidence, answer.probabilities, "confiança abaixo do limiar")
    return Outcome("accept", answer.choice, answer.confidence, answer.probabilities, "aceita")
