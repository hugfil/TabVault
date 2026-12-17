# Tablaturas — protótipo (v0.4.1)

Uma pequena app para organizar e pesquisar as tuas tablaturas. Corre no **PC Windows** (onde está ligado o disco externo com o arquivo) e usa-se no **browser do PC** ou no **Chrome do Android**, na rede Wi-Fi de casa.

**A app nunca apaga nada no arquivo e nunca escreve por cima de um ficheiro.** O conteúdo dos ficheiros nunca é alterado. O arquivo só muda quando tu pedes para criar uma pasta, mover ou mudar um nome, e cada uma dessas alterações fica num histórico que se pode desfazer. O índice, as listas, as tags, as pastas virtuais e tudo o que vem do telemóvel ficam na pasta `dados` da própria app, fora do arquivo.

### Correções da v0.4.1

- Ao tocar Guitar Pro ou MusicXML, o compasso que está a tocar fica sempre visível, logo abaixo da barra de ferramentas (antes ficava tapado por ela).
- MusicXML só com pauta (sem tablatura) já aparece. Antes dava erro ao desenhar.

### Novidades da v0.4

- **Novo visual:** ícones próprios, barra de navegação em baixo no telemóvel (como uma app) e três temas à escolha em **Definições → Aspeto**:
  - **Palco** (o tema por omissão): escuro, com acordes em âmbar. Cansa menos a vista à noite e em palco.
  - **Madeira:** claro e quente, papel creme e pau-rosa, títulos com letra serifada.
  - **Estúdio:** claro e moderno, branco com violeta.
- O botão redondo no canto de cima muda de tema rapidamente.

### Novidades da v0.3

- **Explorar em árvore:** pastas que abrem e fecham, com a vista à escolha: por artista, género, artista › álbum, ordem alfabética (A–Z), pastas do disco ou pastas virtuais. Tem um filtro rápido e botões para expandir e colapsar tudo. A app lembra-se da última vista que escolheste.
- **Dados da música editáveis:** artista, título, álbum e **género** podem ser corrigidos ou acrescentados na app (cartão «Organizar» de cada música, ou «Género…» para vários ficheiros selecionados). Ficam só na app: **os ficheiros não são alterados**. O género também conta na pesquisa.

### Novidades da v0.2

- **Pastas virtuais e tags:** uma organização extra que só existe na app (ex.: «Rock › Anos 80», «Drop D»). O disco fica igual.
- **Organizar o disco a sério:** criar pastas, mover e mudar nomes de ficheiros e pastas, com histórico e «desfazer».
- Listas, tags e pastas virtuais acompanham os ficheiros quando eles mudam de sítio ou de nome.

**Para atualizar a partir de uma versão anterior:** descompacta a nova versão numa pasta nova e copia para lá a pasta `dados` e o `config.ini` da versão antiga. Assim manténs as listas, as tags, as pastas virtuais e a pasta do arquivo.

---

## 1. Instalar (só uma vez)

1. Instala o **Python 3** (versão 3.10 ou mais recente): <https://www.python.org/downloads/>
   - Na primeira janela do instalador, marca **"Add python.exe to PATH"**.
2. Descompacta este zip numa pasta do PC, por exemplo `C:\Tablaturas-app`.
   - Não a ponhas dentro da pasta do arquivo.

## 2. Arrancar

- Faz duplo clique em **`iniciar.bat`**.
- Abre-se uma janela preta (o servidor) e o browser com a app. **Enquanto quiseres usar a app, deixa essa janela aberta.** Para parar, fecha-a.
- Da primeira vez, o Windows pode perguntar se deixa o Python aceder à rede: escolhe **Redes privadas** e clica em **Permitir**. Sem isto, o telemóvel não consegue ligar-se.
- Da primeira vez, o script instala também o `pypdf`, que permite pesquisar o texto dentro dos PDFs. É opcional: sem ele, a app funciona na mesma.

A app arranca com **tablaturas de exemplo** (pasta `exemplos\arquivo`) para poderes experimentar.

## 3. Escolher o teu arquivo

No PC, abre **⚙︎ Definições**, escreve o caminho da pasta no disco externo (por exemplo `E:\Tablaturas`) e carrega em **Usar esta pasta**. A app indexa tudo. Com alguns milhares de ficheiros, isto pode demorar um ou dois minutos da primeira vez. Das vezes seguintes só lê o que mudou.

Também podes mudar a linha `arquivo = …` no ficheiro `config.ini`.

- **Se o disco estiver desligado**, a pesquisa continua a funcionar (o índice fica no PC). Só não abre os ficheiros. O índice não é apagado.
- Quando juntares ficheiros novos ao arquivo, carrega em **⟳ Reindexar agora** (ou reinicia a app).

## 4. Usar no telemóvel Android

1. O telemóvel tem de estar na **mesma rede Wi-Fi** que o PC.
2. Abre no Chrome o endereço que aparece na janela do servidor (e em ⚙︎ Definições), por exemplo `http://192.168.1.20:8765`.
3. No menu ⋮ do Chrome, escolhe **Adicionar ao ecrã principal** para ficar com um ícone.

> Dica: no router, reserva um IP fixo para o PC (chama-se “reserva DHCP”). Assim o endereço não muda.

### Modo offline no Android (usar as listas fora de casa)

O Chrome só deixa uma página guardar ficheiros para uso offline quando ela está em `https`. Em casa, a app usa `http`, por isso é preciso ativar uma opção do Chrome, só uma vez:

1. No Chrome do telemóvel, abre `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
2. Escreve o endereço da app (por exemplo `http://192.168.1.20:8765`), muda a opção para **Enabled** e carrega em **Relaunch**.
3. Abre a app, entra numa lista e carrega em **📱 Guardar no telemóvel**.

A partir daí, essa lista abre sem ligação ao PC: na rua, no ensaio ou em palco. Quando voltares a casa, abre **Listas → ⟳ Atualizar listas guardadas** e o telemóvel recebe as alterações. A sincronização vai **só num sentido (PC → telemóvel)**: o telemóvel nunca altera nada no PC.

Se preferires não mexer nos flags do Chrome, cada lista tem **⬇ Descarregar ZIP**, que copia os ficheiros para o telemóvel.

## 5. O que a app faz

| | |
|---|---|
| **Pesquisar** | Por música, artista, álbum, nome do ficheiro, pasta ou texto da letra (TXT, ChordPro, PDF). Não precisas de acentos: `joao` encontra “João”. Filtros por tipo. |
| **Explorar** | Árvore com vista por artista, género, álbum, A–Z ou pastas, e navegação no arquivo tal como está no disco. |
| **Ver** | TXT e ChordPro com acordes a cor, **transposição** (♭/♯), tamanho da letra e **rolagem automática**. Guitar Pro (.gp3/.gp4/.gp5/.gpx/.gp) e MusicXML desenhados no ecrã, com escolha de pista, tab ou pauta, e **reprodução de som**. Imagens. PDF (no Android abre no leitor de PDF do telemóvel). |
| **Listas** | Setlists ou listas de estudo. Muda a ordem, navega com anterior/seguinte, guarda no telemóvel e descarrega em ZIP. |
| **Editar cópia** | Num TXT ou ChordPro podes editar e guardar como **cópia nova**. O original fica intacto. Funciona também sem ligação: a cópia segue para o PC quando o telemóvel voltar a estar ligado. |
| **Enviar** | Envia ficheiros do telemóvel para o PC. |

## 6. Organizar

Em **Explorar** há separadores: **🌳 Árvore**, **Arquivo**, **Pastas virtuais**, **Tags**, **Recebidos do telemóvel** e **Histórico**.

### Árvore e dados da música

Na **🌳 Árvore**, escolhe em «Ver por» como queres agrupar. O género e o álbum vêm das etiquetas do ficheiro quando existem (o Guitar Pro guarda o álbum, mas nenhum formato guarda o género). Quando não existem, podes acrescentá-los na app. Deixar o artista ou o título vazios faz voltar ao valor automático. Um ✎ ao lado do campo indica que foi editado na app. Ao abrires uma música, o cartão **Organizar** (no fim da página) junta tudo para esse ficheiro.

### Organização virtual (só na app)

- **Pastas virtuais:** cria pastas dentro de pastas (ex.: Rock › Anos 80, Ensaios › Banda). O mesmo ficheiro pode estar em várias. Apagar uma pasta virtual não apaga nenhum ficheiro.
- **Tags:** etiquetas livres como a afinação («Drop D»), a dificuldade ou «para aprender». Contam na pesquisa: escrever `drop` encontra as músicas com a tag «Drop D».
- Para organizar vários ficheiros de uma vez, em **Explorar → Arquivo** carrega em **☐ Selecionar**, marca os ficheiros e escolhe **＋ Pasta virtual**, **＋ Tag** ou **＋ Lista**.

### Organizar o disco

- **＋ Nova pasta no disco**, **Mudar nome desta pasta** e **Mover esta pasta…** em Explorar → Arquivo.
- **Mover no disco…** para vários ficheiros ou pastas selecionados.
- **Mudar nome do ficheiro** e **Mover para outra pasta…** no cartão Organizar de cada música.

Garantias:

- Se já existir um ficheiro ou pasta com o mesmo nome no destino, a app **recusa** e não muda nada. Nunca substitui.
- Não há nenhum botão nem função para apagar ficheiros ou pastas do disco.
- Tudo fica em **Histórico**, com **↶ Desfazer**, e também no ficheiro `dados\historico.txt`. A exceção é «criar pasta»: desfazê-la seria apagar a pasta, por isso a app não o faz. Uma pasta vazia que não queiras podes apagá-la tu no Explorador.
- Listas, tags e pastas virtuais seguem os ficheiros quando eles mudam de sítio ou de nome. Isto também funciona quando moves ou mudas o nome de um ficheiro no Explorador do Windows: ao reindexar, a app reconhece-o pelo tamanho e pela data.
- Se quiseres a app outra vez só de leitura, põe `organizar_disco = nao` no `config.ini`.

### Onde ficam as coisas que vêm do telemóvel

Tudo o que vem do telemóvel (envios e cópias editadas) fica em `dados\recebidos\<data>\`, **sempre como ficheiro novo**. Se o nome já existir, fica `nome (2)`. Estes ficheiros também aparecem na pesquisa e em **Explorar → Recebidos do telemóvel**. Se os quiseres no arquivo, copia-os tu mesmo no Explorador do Windows.

## 7. Como a app reconhece artista e música

Por esta ordem:

1. Etiquetas dentro do ficheiro: título e artista do Guitar Pro (.gp3/.gp4/.gp5/.gp), MusicXML e `{title:}`/`{artist:}` do ChordPro.
2. Nome do ficheiro no formato `Artista - Música.ext`.
3. Pasta: `Artista\Música.ext` ou `Artista\Álbum\Música.ext`.

Pastas genéricas como `Guitar Pro`, `PDF`, `Tabs`, letras soltas (`A`, `B`…) ou datas são ignoradas na procura do artista.

## 8. Segurança do arquivo (o que está garantido)

- A app nunca abre os ficheiros do arquivo para escrever: o conteúdo nunca é alterado.
- No arquivo, a app só faz o que pedires: criar pastas, mover e mudar nomes, sempre com `os.rename` (nunca copia e apaga). Recusa qualquer destino que já exista ou que fique fora do arquivo.
- Não existe nenhuma função para apagar ficheiros ou pastas.
- Os ficheiros vindos do telemóvel vão só para `dados\recebidos`, nunca por cima de outro.
- A app não arranca se a pasta `dados` estiver configurada dentro do arquivo.
- Os testes automáticos (`testes\`) confirmam que, depois de indexar, pesquisar, receber envios, mover, mudar nomes e desfazer, o arquivo tem exatamente os mesmos ficheiros, com o mesmo conteúdo.
- Apagar uma lista ou uma pasta virtual apaga só isso na app, nunca os ficheiros.
- Artista, título, álbum e género editados na app ficam na base de dados da app e nunca são escritos nos ficheiros.

Para correr os testes: `py -3 -m unittest discover testes`

## 9. Limitações deste protótipo

- **Não tem palavra-passe.** Qualquer pessoa na tua rede Wi-Fi pode abrir a app e, desde a v0.2, mover ou mudar nomes no arquivo (nunca apagar). Numa rede de casa não há problema, mas não a uses em redes públicas.
- Mover e mudar nomes no disco só funciona com ligação ao PC. Sem ligação, o telemóvel mostra as listas guardadas, mas não as tags nem as pastas virtuais.
- Nos ficheiros `.gpx` (Guitar Pro 6), artista e título vêm do nome do ficheiro ou da pasta. O ficheiro em si abre normalmente no visualizador.
- PDFs digitalizados (só imagem) não têm texto pesquisável. A pesquisa usa o nome do ficheiro e a pasta.
- Fora de casa, a app só mostra as listas guardadas no telemóvel. Para chegar ao arquivo inteiro fora de casa, um próximo passo seria o Tailscale (VPN gratuita), que também dá `https` e dispensa o flag do Chrome.

## Ficheiros

```
iniciar.bat              arranque com um clique
iniciar-sem-janela.vbs   arranque sem janela (para pôr no Arranque do Windows)
config.ini               pasta do arquivo, pasta de dados, porta e organizar_disco
app\                     código (Python, sem dependências obrigatórias) e app web
exemplos\arquivo\        tablaturas de exemplo
dados\                   criada ao arrancar: índice, listas, tags, pastas virtuais, histórico e ficheiros recebidos
testes\                  testes automáticos
```

Inclui o [alphaTab](https://alphatab.net) (MPL-2.0) para desenhar Guitar Pro e MusicXML, com a fonte Bravura (SIL OFL) e o soundfont Sonivox (Apache 2.0). As licenças estão em `app\static\vendor\alphatab\`.
