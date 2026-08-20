# PTAX Cotação (CSV de fechamento)

Script em Python que baixa o CSV diário de fechamento do Banco Central do
Brasil (todas as moedas, não só as poucas cobertas pela API PTAX), extrai as
moedas que você escolher e salva num `.txt`.

Fonte dos dados: `https://www4.bcb.gov.br/Download/fechamento/AAAAMMDD.csv`

## Escolhendo as moedas

Não tem interface nem argumento de linha de comando pra isso — é só editar a
lista no topo do `main.py`:

```python
MOEDAS = [
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "CHF",
    "ARS",
]
```

Use qualquer símbolo de 3 letras que apareça no CSV do BCB (o arquivo traz
dezenas de moedas, incluindo várias sul-americanas como ARS, CLP, UYU etc.).

## Regra de data

| Situação                            | Data usada          |
|---------------------------------------|----------------------|
| Terça a sexta, antes das 14h          | ontem                |
| Terça a sexta, a partir das 14h       | hoje                 |
| Sábado ou domingo                     | última sexta-feira   |
| Segunda-feira, antes das 14h          | última sexta-feira   |
| Segunda-feira, a partir das 14h       | hoje                 |

Se o arquivo da data calculada não existir (feriado, por exemplo), o script
tenta o dia anterior automaticamente, até achar um arquivo válido.

> O horário de corte (14h) é o horário local da máquina onde o script roda.
> Rodando em servidor fora do Brasil, ajuste `HORA_CORTE` em `main.py` ou
> rode com `TZ=America/Sao_Paulo`.

## Uso

```bash
python main.py
```

Gera um `cotacoes.txt` assim:

```
Cotacao PTAX de 18/08/2026

USD Compra: 5.4321 Venda: 5.4327
EUR Compra: 6.1234 Venda: 6.1245
GBP Compra: 7.0512 Venda: 7.0530
JPY Compra: 0.0367 Venda: 0.0368
CAD Compra: 3.9500 Venda: 3.9550
CHF Compra: 6.3200 Venda: 6.3250
ARS Compra: 0.0055 Venda: 0.0056
```

### Opções

```bash
# mudar o arquivo de saída
python main.py --saida dados/cotacoes.txt

# forçar uma data específica 
python main.py --data 2026-08-17
