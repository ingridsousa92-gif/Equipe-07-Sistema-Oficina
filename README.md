# Oficina 07 — Sistema de Gestão de Ordens de Serviço

Projeto desenvolvido para o Trabalho Prático Final de Lógica de Programação (Python + Streamlit), conforme o tema da Equipe 07.

## Funcionalidades

- Cadastro de clientes e veículos, com validação de campos e placa duplicada.
- Cadastro de serviços (mão de obra) e peças, com preço e estoque.
- Abertura de Ordens de Serviço (OS) com descrição, serviços e componentes.
- Ciclo de status: **Aguardando → Em Manutenção → Concluída**.
- Totalização automática de mão de obra e peças.
- Desconto de **8% para pagamento à vista** na conclusão da OS.
- Baixa automática do estoque de peças quando a OS é concluída.
- Histórico de manutenções pesquisável pela placa.
- Painel com quantidade de OS por status e faturamento líquido das OS concluídas.
- Persistência em arquivos CSV, sem banco de dados.

## Como executar

1. Instale Python 3.10 ou superior.
2. Abra o terminal dentro desta pasta.
3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

4. Inicie o aplicativo:

   ```bash
   streamlit run app.py
   ```

5. O navegador abrirá o sistema. Para encerrar, pressione `Ctrl + C` no terminal.

## Arquivos de dados

Os CSVs são criados automaticamente na primeira gravação:

- `clientes.csv`
- `veiculos.csv`
- `servicos.csv`
- `pecas.csv`
- `ordens_servico.csv`

Mantenha os arquivos CSV na mesma pasta do `app.py` para preservar os registros.

## Observação sobre a regra de estoque

As peças são reservadas na OS e têm seu estoque baixado somente quando a ordem é concluída. Antes da conclusão, o sistema confere novamente se há quantidade suficiente.

## Estrutura do projeto

- `app.py` — aplicação principal, interface, validações e regras de negócio.
- `requirements.txt` — bibliotecas necessárias.
- `README.md` — instruções de instalação e uso.
