# Sales Intelligence

**Em qual canal vale investir a próxima hora de prospecção?** Um organizador comercial para freelancers que acompanha cada empresa do primeiro contato ao recebimento. A análise compara o caixa por hora trabalhada, incluindo o tempo gasto nas oportunidades que não fecharam.

[Explorar a demonstração](https://balchuna.github.io/sales-intelligence/) · [Consulta SQL](sql/channels.sql) · [Testes](test_app.py) · [English](#english)

![Lista de empresas fictícias, próxima ação e ficha comercial](painel.png)

## Leitura do exemplo

As 18 empresas são fictícias. Quinze completaram a janela de 30 dias desde o primeiro contato. Os números abaixo servem para testar decisões, sem representar a carteira ou a renda de uma pessoa.

| Canal inicial | Respostas | Aceites por oportunidade com proposta | Recebido em 30 dias | Caixa por hora | Mediana até receber |
|---|---:|---:|---:|---:|---:|
| WhatsApp | 4/6 | 2/2 | R$ 1.200 | R$ 72,36 | 7,5 dias |
| E-mail | 4/5 | 2/4 | R$ 1.950 | R$ 121,24 | 6 dias |
| Telefone | 2/4 | 1/2 | R$ 1.200 | R$ 197,26 | 10 dias |

O telefone lidera em caixa por hora, mas depende de um único contrato. O e-mail soma mais recebimentos e tem a menor mediana de tempo até a entrada. Eu manteria os canais em teste com ofertas comparáveis. As diferenças de segmento e o volume pequeno impedem atribuir o resultado ao canal.

## Como usar no computador

Requer Python 3.11 ou mais recente. A aplicação usa apenas a biblioteca padrão. No Windows, abra **Abrir.cmd**. Em outros sistemas, execute `python3 app.py --open`. O servidor escuta apenas em `127.0.0.1:8765`. Feche o terminal para encerrar.

1. Use **Nova empresa** ou importe um CSV antes de iniciar o servidor.
2. Em **Editar ficha**, salve a oferta, o rascunho, o canal e a próxima ação.
3. Confira a fonte, as condições de contato e o histórico. Em **Registrar atividade**, escolha **Pronto** após a revisão. O programa não envia mensagens. Registre **Contato** somente depois de um envio confirmado.
4. Registre respostas, propostas, aceite da versão mais recente, pagamentos e tempo. Após uma mudança de etapa, defina uma nova tarefa. **Perdido** e **Não contatar** encerram a ficha.
5. Acompanhe os indicadores em **Resultados**. **Exportar CSV** inclui apenas a seleção filtrada. Para preservar histórico e valores, use **Backup**.

### Importação e privacidade

```sh
python app.py --csv caminho/arquivo.csv
python app.py --open
```

CSV em UTF-8, separado por ponto e vírgula. Exemplo fictício de cabeçalho e registro mínimo.

```csv
empresa;cidade;segmento;origem;oferta;observacao
Oficina Horizonte;São Paulo;Automotivo;Pesquisa web;Orçamento por fotos;Conferir canal
```

Outros campos aceitos incluem `site`, `canal_comercial`, `fonte_1`, `fonte_2`, `data_consulta`, `classe`, `nota`, `mensagem`, `tarefa` e `data` (AAAA-MM-DD). O importador mantém a primeira ficha de cada nome e cidade normalizados. Variações de nome e filiais exigem revisão manual. Todas as fichas começam em revisão. O CSV não restaura atividades.

A base fica em `%LOCALAPPDATA%\BalchunaSales\sales.sqlite3` no Windows ou em `~/BalchunaSales/` nos demais sistemas. Os backups ficam na subpasta `backups`. Para restaurar, encerre o programa, guarde a base atual e copie o backup desejado com o nome `sales.sqlite3`. A base, as cópias e as exportações não são criptografadas pelo aplicativo. Use uma conta de sistema privada e mantenha esses arquivos fora do Git.

A demonstração pública é somente leitura. [example.py](example.py) gera os dados com semente fixa em SQLite na memória. A página estática consome apenas o JSON de exemplo. Não há integração com serviços de envio.

## Modelo e métricas

O [modelo SQLite](sql/schema.sql) separa empresas, oportunidades, contatos, versões de proposta, pagamentos, tempo e notas. A interface acompanha uma oportunidade por empresa. Valores em centavos e tempos em minutos. A visão `ledger` agrega cada relação antes das junções para impedir a multiplicação de valores.

| Indicador | Definição |
|---|---|
| Contratado | Soma das propostas aceitas, com uma versão aceita por oportunidade. |
| Recebido e a receber | Soma das parcelas recebidas e diferença entre contratado e recebido. |
| Respostas | Empresas com ao menos uma resposta divididas pelas empresas contatadas. |
| Taxa de aceite | Oportunidades com aceite divididas pelas oportunidades com proposta. |
| Dias até receber | Mediana da diferença em dias entre primeiro contato e primeiro pagamento, somente para quem pagou. |
| Caixa por hora | Recebimentos divididos pelas horas de prospecção, entrega e retrabalho. Sem tempo registrado, o resultado é indefinido. |

Os totais da carteira usam todo o histórico. A [comparação de canais](sql/channels.sql) atribui cada empresa ao primeiro canal de contato e inclui os dias 0 a 29, além das horas de preparação anteriores ao contato. O último dia da janela deve ter chegado. Empresas ainda sem abordagem entram apenas no total da carteira. Um dia é uma data de calendário. Não há inferência causal.

### Reproduzir e testar

```sh
python example.py
python -m unittest -v
```

Os testes verificam propostas revisadas, recebimentos parciais, encerramento, contato repetido, ausência de resposta, zero horas, janela de observação, duplicidade, edição concorrente e reprodução do exemplo.

## English

**Which acquisition channel deserves the next hour of freelance work?** This single-user Python and SQLite application tracks outreach, quote revisions, payments and time. A read-only [interactive demo in Portuguese](https://balchuna.github.io/sales-intelligence/) uses synthetic data. Run `python app.py --open` for the editable local version.

In the simulated 30-day cohorts, telephone outreach has the highest cash per hour, driven by just one sale. Email collects the most cash and reaches the first payment sooner among paying customers. With only 15 contacted companies and different customer segments, the evidence is too thin to choose a winner. I would test comparable offers across channels before reallocating time.

The SQL counts distinct companies for response rates and distinct quoted opportunities for acceptance. It aggregates payments and work separately to avoid inflated totals across one-to-many joins. Cash per hour includes prospecting, delivery and rework. Zero recorded time produces a missing rate.
