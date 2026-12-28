# Arquitetura do Old School PDF até M5

Old School PDF usa Python e Qt Widgets para a interface desktop. Cada documento
aberto tem um processo local de leitura e edição, gerenciado pela aplicação.

```mermaid
flowchart TD
    App[app.py: composição e tradução] --> UI[UI: MainWindow, painéis, diálogos e temas]
    UI --> Services[Aplicação: contratos, capabilities e tarefas]
    Services --> Reader[PdfWorkspace e PdfViewer]
    Reader --> Transport[QProcess e pipes locais]
    Transport --> Worker[Processo PDF com PyMuPDF]
    Worker --> Revision[Revisões e saídas temporárias verificadas]
    Services --> Output[Publicação local de saídas]
    Services --> Batch[MediaRunner: fila de processamento]
    Batch --> Transport
    Services --> Domain[Domínio: sessão, páginas, erros e estados]
    App --> Infra[Infraestrutura: QSettings e inspeção local]
    UI --> Settings[Porta de persistência local]
    Settings --> Infra
    Infra --> Services
```

## Responsabilidades e dependências

| Camada | Arquivos principais | Responsabilidade |
|---|---|---|
| Composição | `app.py`, `__main__.py` | QApplication, locale pt-BR, QTranslator Qt, injeção dos adaptadores |
| Domínio | `domain/models.py`, `editing.py`, `tasks.py`, `errors.py` | Sessões, intervalos, anotações, campos e invariantes sem Qt ou I/O |
| Aplicação | `application/contracts.py` | Protocols de DocumentService, RenderService, JobService |
| Aplicação | `application/job_service.py` | Registro thread-safe, snapshots imutáveis, estados e cancelamento |
| Aplicação | `application/pdf_viewer.py`, `pdf_output.py` | Sessões, concorrência, cache, histórico e coordenação da publicação ou cancelamento |
| Aplicação | `application/media_runner.py` | Entradas sequenciais por lote, progresso, relatório e repetição de falhas |
| Aplicação | `application/capability_service.py` | Relatório distingue detectado, implementado e marco futuro |
| Infraestrutura | `infrastructure/dependency_probe.py` | Metadados via importlib.metadata e localização no PATH |
| Infraestrutura | `infrastructure/settings_repository.py` | INI, persistência de preferências e QByteArray do Qt, sync atômico |
| Infraestrutura | `infrastructure/pdf_process.py`, `pdf_worker.py`, `pdf_engine.py` | Transporte, prazos, autenticação e operações PDF |
| Infraestrutura | `infrastructure/pdf_editing.py`, `pdf_storage.py`, `local_files.py` | Mutação de revisões descartáveis, validação, históricos e publicação em unidade local |
| Infraestrutura | `infrastructure/pdf_ocr.py`, `pdf_media.py`, `media_output.py` | OCR, conversão, otimização e publicação isolada por entrada |
| Infraestrutura | `infrastructure/pdf_security.py`, `pdf_signatures.py` | Metadados, proteção, redação e assinatura/verificação locais |
| Interface | `ui/main_window.py`, `docks.py`, `document_tools.py`, `edit_dialogs.py` | Menus, painéis e confirmação de comandos de edição |
| Interface | `ui/themes.py`, `icons.py` | Paletas Fusion/QSS e ícones próprios desenhados por QPainter |
| Interface | `ui/pdf_tab.py`, `continuous.py` | Página individual, navegação contínua, seleção, busca e posicionamento |
| Interface | `ui/media_tools.py`, `media_dialogs.py`, `ocr_setup.py` | Entrada das tarefas, configuração opt-in e relatório |
| Interface | `ui/security_tools.py`, `security_dialogs.py` | Opções de proteção, marcas, desenho de assinatura e revisão de resultados |

O motor PyMuPDF é carregado no processo leitor. Os widgets recebem imagens,
metadados e retângulos por sinais. O domínio representa valores da sessão e
da leitura em Python puro.

QSettings é o adaptador concreto de persistência usado pela janela no M0; não se
introduziu uma abstração genérica de repositório sem segundo consumidor. Pode ser
substituído por um Protocol quando os serviços de preferências exigirem outro
backend. Arquivos INI de teste são injetados na composição.

## Sessão documental

`DocumentSession` representa a origem, o caminho da última cópia de trabalho e
o estado de alterações pendentes. `PdfViewer` guarda página, zoom, rotação
visual, busca e a revisão em cada aba. A numeração acompanha a ordem da revisão.

Os contratos síncronos do M0 foram preservados. No fluxo assíncrono do M1,
`PdfViewer` agenda operações e recebe respostas de `PdfProcess`. A imagem
em `ImageBuffer` chega como bytes RGB com dimensões verificadas. A aba converte
o raster para Qt e aplica a seleção e os realces por cima da página.

Para editar, o processo PDF lê a revisão atual, aplica o comando em outro
objeto do motor e grava um snapshot privado. A revisão muda após a validação.
Desfazer/refazer reabre o snapshot correspondente. Renderizações e miniaturas
em cache são invalidadas após a troca. Se o processo da aba falhar, a janela
pode reabrir a última revisão confirmada e iniciar um novo histórico.

## Tarefas

`JobRegistry` registra aberturas, buscas, exportações e lotes na memória da sessão. O visualizador
inicia o registro ao enviar uma operação, atualiza a busca conforme as páginas
são percorridas e conclui com o estado observado.

```mermaid
stateDiagram-v2
    [*] --> Pendente
    Pendente --> Executando: start
    Pendente --> Cancelada: cancel
    Executando --> CancelamentoSolicitado: cancel
    CancelamentoSolicitado --> Cancelada: finish após limpeza
    Executando --> Concluida: finish após validação
    Executando --> Falhou: finish com erro sanitizado
```

O cancelamento de abertura encerra o processo da aba. Na busca, o cancelamento
descarta a resposta da página em curso e interrompe o agendamento seguinte.
A fila mostra o estado cancelado. Exportação e edição têm prioridade sobre
renderização, cópia, inspeção dos objetos da página, páginas em rolagem,
miniaturas e busca. A mesclagem usa um processo dedicado. Ao cancelar exportação
da aba, o processo termina a operação corrente e a publicação é descartada.

O processamento M4 usa um processo separado por entrada e transmite progresso
pelo mesmo protocolo de pipes locais. A interface continua executando operações
do visualizador. Cada entrada tem diretório temporário próprio e é publicada por
renomeação depois da validação. Cancelar elimina a saída incompleta da entrada e
conserva resultados já publicados. A fila preserva estados e erros por tarefa.

## Persistência e segurança

QSettings em INI no AppConfigLocation, sem fallback para registro/outros escopos.
O INI guarda tema, ícones, estilo de texto, restauração de layout, atalhos
e limites do visualizador. Chaves ausentes nos INIs do M0 recebem padrões.
Layout: geometria e saveState com versão 1; objectName estável de cada dock/barra.
Dados desconhecidos ou malformados têm fallback seguro. Erros de escrita têm
mensagem e permitem tentar novamente, cancelar a saída ou sair explicitamente
sem salvar preferências. A área de trabalho pode ser restaurada pelo menu Exibir.
Um identificador interno distingue o INI do aplicativo de arquivos do usuário:
arquivos existentes sem essa identificação nunca são regravados, inclusive
quando fornecidos por engano em `--settings-file`. Não há exclusão automática de
configurações inválidas; um novo caminho permite iniciar com padrões.

O processo valida caminho local, extensão, tipo de arquivo e cabeçalho PDF.
A origem é aberta em leitura. A tela apresenta pixels e trata cliques como
gestos do aplicativo. O motor tem JavaScript desabilitado. A senha passa pelo
pipe local e o campo da aba é limpo no envio. Cópia e edição respeitam as
permissões do PDF.

No M5, o processo da aba recebe opções de segurança pelo pipe local.
Metadados, proteção, redação e assinatura criptográfica usam o mesmo estágio
validado e a mesma publicação do M2. A assinatura visual é uma anotação na
revisão de trabalho. Marcas de redação pertencem à aba e são apagadas quando
o histórico muda. A integração pyHanko é importada no processo PDF apenas
quando usada. Certificados e credenciais são escolhidos a cada operação e
o aplicativo não os grava nas preferências ou no registro da fila.

A exportação grava e sincroniza um temporário na pasta de destino. O processo
reabre a saída e confere sua estrutura, proteção e contagem. Após a validação,
a aplicação verifica cancelamento, identidade da origem e do destino e publica
o PDF. Substituir um destino existente exige confirmação e backup.

Detalhes do prazo, tamanho, cache e isolamento estão na decisão do M1.
[ADR 0002](decisions/0002-m1-viewer.md)

Políticas de edição, exportação e compatibilidade em M2 e M3.
[ADR 0003](decisions/0003-m2-m3-editing.md)

Escolha do motor OCR, modelos locais, conversões e limites de lote.
[ADR 0004](decisions/0004-m4-media.md)

## Interface e acessibilidade

Menus clássicos sempre presentes. Três barras móveis/ocultáveis, três docks
redimensionáveis/flutuantes, QTabWidget com abas fecháveis e reordenáveis.
Ajuda e diagnóstico são páginas locais. Os comandos da leitura acompanham a
aba ativa e os comandos dos próximos marcos indicam disponibilidade futura.
Dois temas Fusion com paleta completa, estados de foco,
nomes acessíveis e estado expresso em texto. Qt 6 fornece escalonamento DPI;
testes visuais em outras escalas/tecnologias assistivas permanecem necessários.

Toda string visível é pt-BR; widgets usam `tr` nos pontos principais e a composição
carrega a tradução Qt pt-BR. Um catálogo próprio de outro idioma ainda não foi
criado; preparar QTranslator não equivale a entregar interface em inglês.

## Impressão (0.8)

`ui/print_tools.py` mostra o diálogo do sistema e calcula a sequência de páginas (intervalo,
ordem e cópias quando o driver não as faz). `PdfViewer.print_pages` pede cada página ao
processo do PDF pela operação `render`, com a escala da impressora e sem passar pelo cache da
tela. `PrintJob` desenha cada imagem no `QPrinter`, ajustada e girada conforme o papel, e
registra progresso e cancelamento na fila. A resolução fica limitada pela permissão de
impressão do PDF.

## Edição do texto original (0.8)

`domain/text_editing.py` concentra as regras sem Qt nem PyMuPDF: validação do texto digitado,
reconstrução de parágrafos, alinhamento, comparação e chaves de família de fonte.
`infrastructure/pdf_text_edit.py` lê os blocos (`read_blocks`) e aplica as trocas
(`replace_blocks`). `infrastructure/system_fonts.py` indexa as fontes do Windows lendo só as
tabelas `name` e `OS/2` e descarta as que proíbem incorporação ou subconjunto.

O processo do PDF expõe `text_blocks` (blocos e imagem da página), `preview_text` (edição numa
cópia descartável e imagem do resultado) e a ação `replace_text` em `edit`, que grava uma
revisão como as demais edições. `replace_blocks` sempre roda numa cópia da revisão: com a
página temporariamente a 0°, apaga a faixa central de cada trecho por redação sem
preenchimento, confere os vizinhos, escreve numa página gêmea com as fontes reduzidas a
subconjunto e a sobrepõe à real, reanexa links desanexados pela redação e confere texto, cor
visível, pixels fora da área, links e anotações. Qualquer divergência levanta erro e a revisão
não é criada. O diálogo `ui/text_edit_dialog.py` guarda o estilo de cada trecho numa
propriedade do formato de caractere do Qt e envia os trechos como dados, nunca como HTML.

## Páginas, marcadores, formulários e Word (0.9)

As regras sem PyMuPDF ficam em `domain/editing.py`: tamanhos de papel, títulos e níveis de
marcadores, nomes de campos. Três módulos novos de infraestrutura rodam no processo do PDF:

- `pdf_pages.py`: `insert_blank`, `crop_pages` e `resize_pages`. O corte converte o retângulo
  visível (com rotação) para o sistema da CropBox. O redimensionamento calcula a matriz do
  espaço do PDF para a página visível antes e depois (`view_matrix`: CropBox e rotação), desenha o
  conteúdo antigo num fluxo novo com `cm` e um recorte na área que era visível, e leva as
  coordenadas das anotações (`Rect`, `QuadPoints`, `InkList`, `Vertices`, `L`, `CL`, `RD`) pela
  mesma matriz. As palavras da página são conferidas antes e depois.
- `pdf_outline.py`: lê o sumário com uma assinatura (hash dos níveis, títulos e páginas), recria
  com `set_toc(collapse=0)` preservando o destino original de quem não mudou de página e
  confere o resultado. A sugestão usa o tamanho de fonte mais frequente como texto comum.
- `pdf_forms.py`: cria e exclui widgets AcroForm. Em páginas giradas grava `/MK /R` para o texto
  do campo sair na orientação certa.

As ações `insert_blank`, `crop_pages`, `resize_pages`, `set_outline`, `add_field` e
`remove_field` passam por `PdfEngine.edit`, como as demais, e cada uma exige a permissão
correspondente do PDF. O processo também expõe `outline` e `suggest_outline`. Na interface,
`ui/organize_tools.py` liga os comandos aos diálogos de `page_dialogs.py`, `outline_dialog.py` e
`field_dialog.py`; o painel de navegação mostra o índice a partir de `PdfViewer.outline`, que é
lido de novo a cada revisão.

A continuação do texto (`overflow: "new_page"` em `replace_blocks`) mede com uma página gêmea
quanto do texto cabe em cada área, por busca binária nas quebras de palavra. As páginas novas
só são criadas depois de conferida a página editada, porque criar páginas invalida os objetos
`Page` já carregados.

`pdf_docx.py` converte para Word com o python-docx, no pipeline de `pdf_media.py`, como as
outras conversões em lote. Para cada página: tabelas com grade (`find_tables`, com o módulo de
layout por IA desligado), blocos de texto divididos em parágrafos pelas regras de
`domain/text_editing.py`, imagens extraídas no formato original (ou renderizadas quando giradas)
e links. A camada invisível do OCR vira texto e a imagem digitalizada sob ela é omitida. O
arquivo é gravado, reaberto e conferido antes de ser publicado.

### Ajustes da 0.9.1 na edição de texto

`_scan` separa linhas lado a lado (`_line_groups`) em blocos próprios, porque o MuPDF junta
células de tabela num bloco só, e reconhece títulos de uma linha centralizados ou à direita.
Antes de reduzir a fonte, `_replace` alarga o bloco (`_widen`), considerando as linhas de texto,
imagens e desenhos vizinhos, e dá uma folga de altura para a linha nova. `_place` escreve numa
página gêmea e confere o texto lido de volta, porque o MuPDF pode descartar linhas finais
dizendo que coube. `_renders_exactly` troca para a fonte padrão quando a fonte instalada não
devolve as mesmas letras. A prévia aceita `view` para mostrar as páginas de continuação.

## Numeração, marca d'água, substituir e desenho (0.10)

`domain/stamps.py` guarda as regras sem PyMuPDF: posições, formatos de numeração, campos
`[página]`, `[total]`, `[data]` e `[arquivo]`, fontes, cores e limites.

`pdf_stamps.py` grava cabeçalho, rodapé e marca d'água. Cada marca é desenhada numa página
auxiliar do tamanho da página visível e entra como Form XObject chamado por um fluxo de
conteúdo só dela. `show_pdf_page` cuida dos recursos da página; a matriz é refeita com
`view_matrix` (CropBox e rotação), porque o posicionamento do PyMuPDF erra em páginas giradas
com CropBox deslocada. O dicionário `/PieceInfo/OldSchoolPDF` da página lista os fluxos do
programa, o que permite trocar e remover a marca depois de gravar e reabrir.

O texto do cabeçalho é escrito com `TextWriter` e uma fonte embutida (cerca de 1 KB por página).
A marca d'água de texto passa por SVG com texto em contorno e volta como PDF só com desenhos,
então não aparece na extração de texto. A opacidade fica num `ExtGState` dentro do XObject.
Depois de aplicar, uma prévia pequena da página confere se a marca ficou visível.

A edição do texto original usa redação, que junta os fluxos e refaz os recursos da página.
`replace_blocks` tira os fluxos do programa antes (`detach`) e os devolve depois (`reattach`),
recolocando os XObjects nos recursos. `read_blocks` marca como não editável o texto que só
existe por causa desses fluxos (`stamp_areas`). O alargamento de blocos ignora desenhos
semitransparentes, e a conversão para Word tira as marcas d'água do documento em memória.
`_wrap_contents`, no redimensionamento, passou a envolver os fluxos antigos com dois fluxos
novos, sem copiá-los, para que as marcas continuem removíveis.

`pdf_replace.py` faz Localizar e substituir sobre os blocos de `read_blocks`: `find_text` lista
as ocorrências com contexto; `replace_matches` monta o texto novo de cada bloco (`splice`
mantém o estilo do trecho onde a ocorrência começa) e chama `replace_blocks`. Se um bloco
falha, a cópia de trabalho ficou pela metade: `PdfEngine._replace_matches` recomeça numa cópia
nova, primeiro refazendo a página bloco a bloco e depois sem o bloco que falhou
(`ReplaceState`), e devolve no relatório o que ficou de fora.

As anotações novas ficam em `pdf_editing.py`: texto riscado, desenho à mão (`InkList`), linha e
seta (`L` com ponta fechada). Mover linhas e desenhos desloca os pontos com
`transform_annotation`, a mesma rotina usada no redimensionamento. Na interface, `PdfCanvas` tem
um modo de traço com prévia ao vivo, e `PdfTab` mostra a barra de cor e espessura; a janela
compartilha a escolha entre as abas. `ui/stamp_tools.py` liga os comandos aos diálogos de
`ui/stamp_dialogs.py`.

## Início, mascote e recuperação (0.11)

`ui/home_page.py` é só apresentação: emite a tarefa escolhida ou o arquivo recente.
`ui/start_tools.py` decide o que fazer. Tarefas que escolhem os próprios arquivos disparam o
comando da janela; as outras pedem um PDF e ficam em espera (`_waiting`) até a página aparecer.
Trocar de aba, um erro de abertura ou a falta de permissão cancelam a espera.

`ui/mascot.py` desenha o Tubinho em código, numa grade de 48 × 48, com expressões e poses.
`mascot_pixmap` amplia por um fator inteiro, considerando a densidade da tela, para não borrar.
`ui/welcome.py` tem a tela de abertura, as dicas e o diálogo de recuperação. `app.main` mostra a
abertura antes de criar a janela; quando há um PDF na linha de comando, ela não segura o documento.

`infrastructure/recovery.py` guarda o trabalho não gravado. Cada documento editado tem uma pasta
`sessao-*` dentro de `recuperacao`, ao lado das preferências, com:

- as revisões de `PdfHistory`, já sincronizadas no disco por `save_validated`;
- `em-uso.lock`, um `QLockFile` que só a morte do processo dono libera;
- `sessao.json`, com o original, o nome da última revisão, a página e o horário, gravado com troca
  atômica.

`PdfViewer._remember_work` mantém o registro igual ao estado da aba: ele existe só enquanto há
alterações por gravar. Na limpeza, o registro sai antes das revisões; se ela parar no meio, algo
descartado não volta a ser oferecido. `RecoveryStore.pending` ignora pastas com trava viva,
registros inválidos e nomes que não sejam de uma revisão da própria pasta, e apaga sobras sem
registro com mais de uma hora. Sem acesso à pasta, ou com o recurso desligado, o programa usa a
pasta temporária do sistema, como antes.
