# Old School PDF

[![Última versão](https://img.shields.io/github/v/release/Reinaldo-Porfirio/old-school-pdf?label=vers%C3%A3o)](https://github.com/Reinaldo-Porfirio/old-school-pdf/releases/latest)
[![Testes](https://github.com/Reinaldo-Porfirio/old-school-pdf/actions/workflows/quality.yml/badge.svg)](https://github.com/Reinaldo-Porfirio/old-school-pdf/actions/workflows/quality.yml)
[![Licença AGPL-3.0](https://img.shields.io/badge/licen%C3%A7a-AGPL--3.0-blue)](LICENSE)
![Windows 10 e 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0a246a)

> Grátis para sempre. Sem assinatura, sem cadastro, sem nuvem. Você baixa e é seu.

Editor de PDF para Windows que funciona **sem internet**, com visual de software
dos anos 2000: relevo 3D, barras de título em degradê, ícones coloridos e menus
completos. Nada de minimalismo.

![Tela inicial com o Tubinho e as tarefas do dia a dia](docs/screenshots/tela-inicial.png)

![Old School PDF com o visual Clássico 2000](docs/screenshots/classico-2000-pdf.png)

## ⬇️ Baixar

**[Página de downloads da versão mais recente](https://github.com/Reinaldo-Porfirio/old-school-pdf/releases/latest)**

| Arquivo | Para quem |
|---|---|
| [**OldSchoolPDF-0.11.0-setup.exe**](https://github.com/Reinaldo-Porfirio/old-school-pdf/releases/download/v0.11.0/OldSchoolPDF-0.11.0-setup.exe) (≈ 45 MB) | **Recomendado.** Instalador com atalhos e desinstalação. Não pede administrador. |
| [**OldSchoolPDF-0.11.0-sem-instalar.zip**](https://github.com/Reinaldo-Porfirio/old-school-pdf/releases/download/v0.11.0/OldSchoolPDF-0.11.0-sem-instalar.zip) (≈ 59 MB) | Para quem não quer instalar: extraia em qualquer pasta e abra `OldSchoolPDF.exe`. |

**Requisitos:** Windows 10 ou 11 de 64 bits e cerca de 140 MB livres em disco. Não precisa
de Python, de conta nem de internet. Foi testado no Windows 11. O Windows 10 é aceito,
mas ainda não foi testado.

> **"O Windows protegeu o computador"?** O instalador ainda não tem assinatura de
> código, então o SmartScreen avisa na primeira vez. Clique em **Mais informações >
> Executar assim mesmo**. Para conferir se o arquivo é o original, compare o
> SHA-256 com o publicado na [página da versão](https://github.com/Reinaldo-Porfirio/old-school-pdf/releases/latest)
> (no PowerShell: `Get-FileHash .\OldSchoolPDF-0.11.0-setup.exe`).

## O que ele faz

- **Começar fácil:** a tela inicial pergunta o que você quer fazer e o **Tubinho**, o monitor
  de tubo do programa, leva você até lá. Tem arquivos recentes e Dica do dia.
- **Não perder trabalho:** se faltar luz ou o programa cair, as alterações não gravadas são
  oferecidas na próxima abertura.
- **Ler:** abas, miniaturas, zoom, rolagem contínua, busca com acentos e cópia de texto.
- **Organizar:** mesclar, dividir, extrair, reordenar arrastando miniaturas, girar e excluir páginas,
  inserir páginas em branco, cortar margens e mudar o tamanho do papel (A4, A5, Carta, Ofício).
- **Marcadores:** índice clicável no painel lateral e editor de sumário, com sugestão automática
  pelos títulos do texto.
- **Anotar e desenhar:** destaque, sublinhado, texto riscado, comentários, caixas de texto,
  carimbos, formas, imagens, caneta para desenhar à mão, linhas e setas, com cor e espessura.
- **Numerar e marcar:** numeração de páginas (Página 1 de 10), cabeçalho e rodapé com data e
  nome do arquivo, e marca d'água de texto ou imagem, removíveis depois.
- **Localizar e substituir:** troca uma palavra ou frase no documento inteiro, direto no texto
  do PDF, mantendo a fonte.
- **Editar o texto original:** troca o texto de parágrafos, títulos e valores direto no PDF,
  com prévia lado a lado, negrito e itálico, a mesma fonte do documento quando ela estiver
  instalada no Windows e verificação automática do resultado ([como funciona](#editar-o-texto-do-pdf)).
- **Imprimir:** diálogo do Windows com intervalo, cópias e ajuste automático ao papel.
- **Formulários:** cria campos de texto, caixas de marcar e listas desenhando na página, e preenche
  campos AcroForm compatíveis.
- **Converter:** PDF para Word (.docx) editável, imagens para PDF, PDF para PNG/JPEG, extração de
  texto e imagens, compactação e lotes ([sobre o Word](#converter-para-word)).
- **OCR local:** torna pesquisáveis os PDFs digitalizados, em português e inglês ([veja como ativar](#ativar-o-ocr)).
- **Segurança:** senha AES-256, remoção de metadados, redação rasterizada, assinatura visual e
  assinatura digital com certificado PKCS#12, com verificação offline.
- **Sempre uma cópia:** o original nunca é sobrescrito. Desfazer e refazer percorrem as revisões.

Tudo é processado no seu computador. Nenhum arquivo é enviado para a internet.

## Instalar no Windows

Execute o `setup.exe`. O instalador:

- instala só para o seu usuário, sem pedir administrador (ou para todos, se preferir);
- cria atalhos no menu Iniciar e, se você quiser, na área de trabalho;
- pode colocar o Old School PDF em **Abrir com** para arquivos `.pdf`, sem trocar o seu leitor padrão;
- vem com tudo incluído, até a assinatura digital.

Para desinstalar, use **Configurações > Aplicativos > Old School PDF**. A desinstalação
remove programa, atalhos e associações. As preferências e as alterações ainda não
recuperadas ficam em `%LOCALAPPDATA%\Old School PDF` e não são apagadas.

Na versão **sem instalar**, basta apagar a pasta extraída.

## Ativar o OCR

O reconhecimento de texto usa o Tesseract, que já vem dentro do programa, mas os
**modelos de idioma são baixados à parte**:

1. Baixe [`por.traineddata`](https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/por.traineddata)
   (português) e/ou [`eng.traineddata`](https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/eng.traineddata)
   (inglês) do repositório oficial `tessdata_fast`.
2. Coloque os arquivos numa pasta, por exemplo `Documentos\tessdata`.
3. No programa, abra **OCR > Configurar OCR local…**, escolha a pasta e valide.

## Executar a partir do código-fonte

Para quem quer estudar ou modificar o código. Requer Windows x64,
[Git](https://git-scm.com/) e o [uv](https://docs.astral.sh/uv/), que pode ser instalado com
`winget install astral-sh.uv`. O uv baixa o Python certo (3.12 a 3.14) sozinho.

```powershell
git clone https://github.com/Reinaldo-Porfirio/old-school-pdf.git
cd old-school-pdf
uv sync --frozen --extra signing
uv run --no-sync python -m oldschoolpdf
```

Sem `--extra signing`, os comandos de assinatura digital ficam desabilitados. A
primeira instalação baixa Python e pacotes. Depois dela, o aplicativo funciona
offline. Também é possível abrir um PDF direto:

```powershell
uv run --no-sync python -m oldschoolpdf "D:\Documentos\Relatório.pdf"
```

Com Python já instalado, uma alternativa sem uv:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[signing]"
.\.venv\Scripts\python.exe -m oldschoolpdf
```

Outras opções: `--settings-file C:\pasta\preferencias.ini` usa um arquivo de
preferências separado, e `--smoke-test` abre a janela, grava as preferências e fecha
sozinho, para diagnóstico.

## Ler e editar PDFs

- Use `Ctrl+O` ou solte PDFs locais na janela. Cada arquivo abre em uma aba e
  pede a senha na própria aba quando necessário.
- Clique em uma miniatura, informe a página ou pressione `Page Up` e `Page Down`.
  Use a lista de zoom, os botões de ajuste ou `Ctrl` com a roda do mouse.
- Abra a busca com `Ctrl+F`. Pressione `Enter` para procurar e navegue com `F3` e
  `Shift+F3`. A busca usa a camada de texto do documento.
- Arraste sobre o texto com a seleção por área ativada. `Ctrl+C` copia a área ou
  a página inteira quando o PDF permite cópia.
- Em **Documento**, mescle PDFs e revise a ordem e a contagem de páginas. Divida
  ou extraia intervalos como `2–4,6–8`. Arraste miniaturas para reordenar ou use
  o menu Documento para mover, girar e excluir páginas da cópia de trabalho.
- Ainda em **Documento**: **Inserir páginas em branco**, **Cortar margens** (automático,
  medidas fixas ou restaurar) e **Mudar o tamanho do papel**, que centraliza e ajusta o
  conteúdo sem distorcer. O corte só esconde a área de fora; para apagar de verdade, use a
  redação.
- **Documento > Marcadores** edita o sumário: adicionar, renomear, mudar a página, subir,
  descer, recuar e avançar níveis, ou **sugerir pelos títulos do texto**. A aba **Índice** do
  painel lateral mostra os marcadores; clique em um para ir à página.
- **Documento > Criar campo de formulário**: arraste o retângulo na página e escolha texto,
  texto de várias linhas, caixa de marcar ou lista suspensa.
- **Documento > Numeração, cabeçalho e rodapé** numera as páginas e escreve textos no topo e
  no pé, com campos para número, total, data e nome do arquivo e prévia em tamanho real.
  **Documento > Marca d'água** aplica CONFIDENCIAL, CÓPIA, RASCUNHO (ou o seu texto) ou um
  logotipo, transparente, atrás ou na frente do conteúdo. A marca de texto vira desenho e não
  entra na busca, na cópia nem no Word. Os dois podem ser trocados ou removidos depois, mesmo
  com o arquivo salvo e reaberto.
- **Editar > Localizar e substituir** (`Ctrl+H`) lista cada ocorrência com o trecho ao redor;
  desmarque o que não quiser e troque o resto de uma vez. O que não couber fica como estava e
  aparece num aviso.
- Em **Editar > Anotações** ou no painel **Edição**, escolha a ferramenta e
  indique a área na página. A **caneta**, a **linha** e a **seta** desenham com o mouse, com a
  cor e a espessura escolhidas na barra que aparece sobre a página. Selecione uma anotação para mover, editar o texto
  ou excluí-la conforme o tipo. O comando **Preencher formulário** lista os
  campos da página atual.
- **Ctrl+P** imprime com o diálogo do Windows: intervalo, página atual, cópias e ordem.
  Páginas deitadas giram para ocupar o papel. A impressão aparece na fila e pode ser cancelada.
- **Ctrl+Z** e **Ctrl+Y** percorrem as revisões. **Ctrl+Shift+S** grava um PDF
  separado. Um asterisco indica alterações pendentes. A fila permite cancelar
  exportações antes da publicação.
- **Exibir > Rolagem contínua** permite percorrer várias páginas no mesmo painel.
- `F1` abre a ajuda local. A lista de atalhos está em **Ferramentas > Preferências**.

## Editar o texto do PDF

![Editor de texto lado a lado](docs/screenshots/editor-de-texto.png)

**Editar → Editar texto do PDF** (Ctrl+E) mostra a página com os blocos de texto numerados.
Escolha um bloco, edite à direita e confira em **Gerar prévia**. **Aplicar ao PDF** cria uma
revisão nova, que pode ser desfeita com Ctrl+Z; o arquivo original nunca é alterado.

Como a edição é feita com segurança:

1. Apaga só a faixa central das letras do bloco, sem pintar nada por cima, preservando fundos,
   imagens e o texto vizinho.
2. Confere que o bloco sumiu por inteiro e que nenhum outro texto foi afetado.
3. Escreve o texto novo no mesmo lugar com a mesma família de fonte, usando a versão completa
   instalada no Windows quando o PDF só trouxer um pedaço dela (fontes cuja licença proíbe
   incorporação são ignoradas). Só as letras usadas são embutidas.
4. Confere o texto gravado, os pixels fora da área editada, a cor visível, os links e as
   anotações. Se algo divergir, a edição é cancelada e nada muda.

Se o texto novo for maior, o bloco primeiro usa a largura livre ao lado, até a margem do
texto ou o próximo objeto da linha. Depois, escolha reduzir a fonte (até 85% ou 70%), expandir
o bloco para baixo até o próximo conteúdo ou **continuar o restante numa página nova**, inserida logo depois
da atual, sem reduzir a fonte. A prévia mostra a página editada e as páginas de
continuação. Células de tabela e itens de lista são editados um a um, sem desmanchar as
colunas. Não podem ser editados: páginas digitalizadas (o texto é
imagem), a camada invisível do OCR, texto girado ou vertical, texto sobre campos de formulário
e escrita da direita para a esquerda. Tabelas e colunas funcionam bloco a bloco. Editar um PDF
assinado digitalmente invalida a assinatura; o programa avisa antes.

## Converter para Word

**Ferramentas > Converter para Word (.docx)** cria um documento editável, sem internet e sem
serviço online. O conversor é do próprio projeto:

- o texto vira parágrafos com a fonte, o tamanho, o negrito, o itálico e a cor do PDF, e as
  linhas quebradas voltam a formar parágrafos (inclusive palavras hifenizadas);
- títulos ganham os estilos de título do Word, o que deixa o painel de navegação dele pronto;
- tabelas com grade viram tabelas do Word; imagens e links são mantidos;
- cada página do PDF começa numa página nova, com o mesmo tamanho e orientação;
- páginas com OCR viram texto; digitalizações sem OCR entram como imagem, e o relatório avisa.

O resultado segue o fluxo do texto, como um documento digitado. Colunas, caixas posicionadas e
desenhos vetoriais podem mudar de lugar ou ficar de fora. A conversão usa o arquivo gravado no
disco; salve as alterações da aba antes. Funciona em lote, com vários PDFs de uma vez.

## Proteger, redigir e assinar cópias

- **Remover metadados** permite escolher campos da ficha Info e apagar o XMP
  completo. A operação preserva o conteúdo das páginas, campos e anexos.
- **Proteger cópia com senha** grava AES-256 com senhas distintas de abertura
  e proprietário. A autorização de proprietário é exigida para mudar a
  proteção ou os metadados de um PDF já criptografado.
- **Marcar área para redação** e **Exportar redação rasterizada** geram um PDF
  novo com páginas em imagens de 150 DPI. Revise todas as ocorrências visíveis
  antes de exportar. A cópia perde texto pesquisável, OCR, links, formulários
  e assinaturas. Aceita PDFs sem criptografia de até 100 páginas.
- **Inserir assinatura visual** coloca um desenho ou PNG/JPEG como anotação.
  A assinatura visual é uma marca gráfica sem verificação criptográfica.
- **Assinar digitalmente uma cópia** usa um certificado PKCS#12 local.
  **Verificar assinaturas digitais** mostra integridade, cobertura e confiança
  baseada nas raízes X.509 fornecidas. A avaliação é offline.

O INI de preferências fica em `%LOCALAPPDATA%\Old School PDF\settings.ini`. O
caminho efetivo aparece em **Ferramentas > Preferências > Local e privacidade**.
Ele guarda aparência, atalhos, organização da janela, limites de leitura e a lista de
arquivos recentes, que pode ser desligada. As versões de trabalho das abas editadas ficam
na pasta `recuperacao`, ao lado dele, até você fechar a aba. Página,
zoom e revisões ficam na sessão da aba. A gravação atômica exige a identificação do
Old School PDF em arquivos INI preexistentes e preserva outros arquivos indicados
por engano.

## Desenvolvimento e testes

Antes da suíte, defina `OLDSCHOOLPDF_TEST_TESSDATA` como a pasta que contém os
modelos `por.traineddata` e `eng.traineddata` se quiser executar o OCR real.
Sem essa variável, só os casos com reconhecimento real ficam de fora. O teste de
OCR indisponível continua ativo. Sem o extra `signing`, o caso com certificado
sintético é ignorado, e o teste de disponibilidade dos comandos continua ativo.

```powershell
uv sync --frozen --extra signing
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
$env:QT_QPA_PLATFORM = 'offscreen'
uv run --no-sync pytest -v
uv run --no-sync python -m build --no-isolation
```

`offscreen` serve para testes headless. Remova a variável para abrir a janela
normal: `Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue`.
Os testes usam arquivos temporários, não as preferências reais. A
[CI](https://github.com/Reinaldo-Porfirio/old-school-pdf/actions/workflows/quality.yml)
roda lint, testes e build no Windows com Python 3.12, 3.13 e 3.14 a cada envio.
Linux ainda não foi validado.

### Gerar o executável e o instalador

Requer o [Inno Setup 6](https://jrsoftware.org/isinfo.php) para a última etapa
(`winget install JRSoftware.InnoSetup`).

```powershell
uv sync --frozen --extra signing
uv run --no-sync python packaging/build.py
```

O script gera o ícone e as imagens do assistente a partir do logo, monta o
executável com PyInstaller em `dist/pyinstaller/OldSchoolPDF`, testa a abertura
do programa e o leitor de PDF empacotado e cria `dist/OldSchoolPDF-<versão>-setup.exe`.
Use `--sem-instalador` para parar no executável.

## Estrutura e documentação

- `src/oldschoolpdf/domain`: modelos e invariantes sem Qt.
- `src/oldschoolpdf/application`: contratos e serviços, sem widgets.
- `src/oldschoolpdf/infrastructure`: QSettings, inspeção local e processos PDF.
- `src/oldschoolpdf/ui`: janela, painéis, diálogos, tema e ícones SVG próprios.
- `packaging/`: lançador, especificação do PyInstaller, script do instalador, build e textos de licença incluídos no executável.
- [Conceitos visuais](docs/concepts/README.md) que deram origem ao tema Clássico 2000.
- [Arquitetura](docs/architecture.md), [decisões de projeto](docs/decisions),
  [plano de teste](docs/test_plan.md), [guia do usuário](docs/user_guide.md),
  [especificação](docs/product_spec.md) e [histórico de versões](CHANGELOG.md).

O projeto se chamava **DocForge Ultimate** até a versão 0.5.0. Os registros
históricos em `docs/decisions` mantêm o nome antigo.

## Licença

Código sob **AGPL-3.0-or-later**, com PyMuPDF pela opção AGPLv3. Você pode usar,
estudar, modificar e compartilhar. Quem distribuir versões modificadas, inclusive
como serviço em rede, precisa publicar o código delas sob a mesma licença.
Consulte [LICENSE](LICENSE) e os [avisos de terceiros](THIRD_PARTY_NOTICES.md).
