"""Funções de validação (usadas pelo back-end antes de qualquer gravação)."""
import re


def so_digitos(texto):
    return re.sub(r"\D", "", texto or "")


def cpf_valido(cpf):
    """Valida CPF pelo cálculo real dos dois dígitos verificadores."""
    c = so_digitos(cpf)
    if len(c) != 11 or c == c[0] * 11:  # rejeita 111.111.111-11 etc.
        return False
    for n in (9, 10):
        soma = sum(int(c[i]) * (n + 1 - i) for i in range(n))
        digito = (soma * 10) % 11 % 10
        if digito != int(c[n]):
            return False
    return True


def email_valido(email):
    return bool(re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email or ""))


def telefone_valido(tel):
    t = so_digitos(tel)
    if len(t) not in (10, 11) or not 11 <= int(t[:2]) <= 99:
        return False
    return len(t) == 10 or t[2] == "9"  # celular começa com 9


def senha_forte(senha):
    """Retorna lista de problemas (vazia = senha forte)."""
    erros = []
    if len(senha) < 8: erros.append("a senha deve ter no mínimo 8 caracteres")
    if not re.search(r"[a-z]", senha): erros.append("a senha precisa de letra minúscula")
    if not re.search(r"[A-Z]", senha): erros.append("a senha precisa de letra maiúscula")
    if not re.search(r"[\d\W_]", senha): erros.append("a senha precisa de número ou símbolo")
    return [e.capitalize() + "." for e in erros]
