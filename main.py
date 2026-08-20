#!/usr/bin/env python3
"""
Cotação PTAX (fechamento) via arquivo CSV diário do Banco Central do Brasil.

Fonte: https://www4.bcb.gov.br/Download/fechamento/AAAAMMDD.csv
Esse arquivo traz TODAS as moedas do dia (compra/venda), diferente da API
pública do PTAX que só cobre um punhado de moedas.

Regra de data:
- Terça a sexta, antes das 14h     -> cotação de ONTEM
- Terça a sexta, a partir das 14h -> cotação de HOJE
- Sábado ou domingo               -> cotação da ÚLTIMA SEXTA-FEIRA
- Segunda-feira, antes das 14h    -> cotação da ÚLTIMA SEXTA-FEIRA
- Segunda-feira, a partir das 14h -> cotação de HOJE

Se o arquivo da data calculada não existir (feriado, por exemplo), o script
tenta automaticamente o dia anterior, até achar um arquivo válido.
"""

import argparse
import datetime as dt
from pathlib import Path
import requests

# --------------------------------------------------------------------------
# EDITE A LISTA ABAIXO PARA ESCOLHER QUAIS MOEDAS VÃO APARECER NO TXT.
# Use o símbolo de 3 letras (USD, EUR, GBP, JPY, ARS, CLP, ...).
# --------------------------------------------------------------------------
MOEDAS = [
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "CHF",
    "ARS",
]

URL_BASE = "https://www4.bcb.gov.br/Download/fechamento/{data}.csv"
HORA_CORTE = dt.time(14, 0)

# Layout do arquivo (campos separados por ";", sem cabeçalho):
# 0 = data (AAAAMMDD) | 1 = código do BC | 2 = tipo (A/B) | 3 = símbolo
# 4 = taxa de compra  | 5 = taxa de venda
IDX_SIMBOLO = 3
IDX_COMPRA = 4
IDX_VENDA = 5


def data_referencia(agora: dt.datetime) -> dt.date:
    """Calcula a data de cotação a ser buscada, seguindo a regra de negócio."""
    hoje = agora.date()
    dia_semana = hoje.weekday()  # 0=segunda ... 5=sábado, 6=domingo

    if dia_semana in (5, 6):  # sábado ou domingo -> última sexta
        dias_para_sexta = (dia_semana - 4) % 7
        return hoje - dt.timedelta(days=dias_para_sexta)

    if dia_semana == 0:  # segunda-feira
        if agora.time() >= HORA_CORTE:
            return hoje
        return hoje - dt.timedelta(days=3)  # sexta anterior

    # terça a sexta
    if agora.time() >= HORA_CORTE:
        return hoje
    return hoje - dt.timedelta(days=1)


def baixar_csv(data: dt.date) -> str:
    """Baixa o texto do CSV de fechamento para uma data (AAAAMMDD)."""
    url = URL_BASE.format(data=data.strftime("%Y%m%d"))
    resp = requests.get(url, timeout=15)
    if resp.status_code == 404:
        raise FileNotFoundError(url)
    resp.raise_for_status()
    
    try:
        return resp.content.decode("latin-1")
    except UnicodeDecodeError:
        return resp.content.decode("utf-8", errors="replace")


def buscar_todas_as_cotacoes(data: dt.date, tentativas_maximas: int = 10, debug: bool = False):
    """
    Baixa e parseia o CSV de fechamento, tentando dias anteriores caso o
    arquivo da data pedida ainda não exista.
    """
    data_tentativa = data
    for _ in range(tentativas_maximas):
        try:
            texto = baixar_csv(data_tentativa)
        except FileNotFoundError:
            data_tentativa -= dt.timedelta(days=1)
            continue

        cotacoes = {}
        for linha in texto.splitlines():
            linha = linha.strip()
            if not linha:
                continue
            campos = linha.split(";")
            if debug:
                print("linha bruta:", campos)
            if len(campos) <= max(IDX_SIMBOLO, IDX_COMPRA, IDX_VENDA):
                continue
            simbolo = campos[IDX_SIMBOLO].strip().upper()
            try:
                compra = float(campos[IDX_COMPRA].strip().replace(",", "."))
                venda = float(campos[IDX_VENDA].strip().replace(",", "."))
            except ValueError:
                continue
            cotacoes[simbolo] = {"compra": compra, "venda": venda}

        if cotacoes:
            return data_tentativa, cotacoes

        data_tentativa -= dt.timedelta(days=1)

    return None, {}


def salvar_txt(data: dt.date, cotacoes: dict, moedas: list, caminho: Path):
    linhas = [f"Cotacao PTAX de {data.strftime('%d/%m/%Y')}", ""]
    for moeda in moedas:
        info = cotacoes.get(moeda.upper())
        if info is None:
            linhas.append(f"{moeda.upper()} -> nao encontrada no arquivo do dia")
            continue
        linhas.append(
            f"{moeda.upper()} Compra: {info['compra']:.4f} Venda: {info['venda']:.4f}"
        )
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Busca cotações no CSV de fechamento do BCB")
    parser.add_argument(
        "--saida",
        default="cotacoes.txt",
        help="Caminho do arquivo de saída (padrão: cotacoes.txt)",
    )
    parser.add_argument(
        "--data",
        help="Força uma data (YYYY-MM-DD) em vez da data/hora atual do sistema.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Imprime cada linha bruta do CSV.",
    )
    args = parser.parse_args()

    if args.data:
        agora = dt.datetime.combine(dt.date.fromisoformat(args.data), dt.datetime.now().time())
    else:
        agora = dt.datetime.now()

    data_alvo = data_referencia(agora)
    print(f"Data de referência calculada: {data_alvo.strftime('%d/%m/%Y')}")

    data_efetiva, cotacoes = buscar_todas_as_cotacoes(data_alvo, debug=args.debug)
    if data_efetiva is None:
        print("Não encontrei nenhum arquivo de fechamento nos últimos dias. Abortando.")
        return

    if data_efetiva != data_alvo:
        print(f"Aviso: não havia arquivo para {data_alvo.strftime('%d/%m/%Y')}, usando {data_efetiva.strftime('%d/%m/%Y')}.")

    for moeda in MOEDAS:
        info = cotacoes.get(moeda.upper())
        if info is None:
            print(f"  -> {moeda.upper()}: não encontrada no arquivo")
        else:
            print(f"  -> {moeda.upper()} Compra: {info['compra']:.4f} Venda: {info['venda']:.4f}")

    saida = Path(args.saida)
    salvar_txt(data_efetiva, cotacoes, MOEDAS, saida)
    print(f"\nArquivo salvo em: {saida.resolve()}")


if __name__ == "__main__":
    main()