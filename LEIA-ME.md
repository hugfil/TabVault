# TabVault

As tuas tablaturas de guitarra (TXT, ChordPro, PDF, Guitar Pro, MusicXML, imagens) organizadas e pesquisáveis por artista e música. Corre no **PC Windows** (onde está ligado o disco externo com o arquivo) e usa-se no **browser do PC** ou no **Chrome do Android**, na rede Wi-Fi de casa.

**O TabVault nunca apaga nada no arquivo e nunca escreve por cima de um ficheiro.** O conteúdo dos ficheiros nunca é alterado. O arquivo só muda quando tu pedes para criar uma pasta, mover ou mudar um nome, e cada uma dessas alterações fica num histórico que se pode desfazer.

O que mudou em cada versão está em [NOVIDADES.md](NOVIDADES.md).

## Onde fica cada coisa

| | Onde | Quem lhe mexe |
|---|---|---|
| **Programa** | `%LOCALAPPDATA%\Programs\TabVault` | Só o instalador e as atualizações |
| **Os teus dados** (listas, tags, pastas virtuais, histórico, definições, ficheiros vindos do telemóvel) | `Documentos\TabVault` | Só a app. As atualizações e a desinstalação **nunca** lhes tocam |
| **O teu arquivo** de tablaturas | Onde quiseres (ex.: `E:\Tablaturas`) | Ninguém apaga nem escreve por cima |

---

## 1. Instalar

1. Abre a página das versões no GitHub: <https://github.com/hugfil/tablaturas/releases/latest>
2. Descarrega `TabVault-Setup-<versão>.exe` e faz duplo clique.
   - Como o instalador não tem assinatura digital paga, o Windows pode mostrar «O Windows protegeu o seu PC». Carrega em **Mais informações → Executar assim mesmo**.
   - Não pede palavra-passe de administrador e **não precisa do Python**.
3. Escolhe se queres o atalho no ambiente de trabalho e se o TabVault abre quando o Windows arranca (assim o telemóvel pode ligar-se logo).
4. Da primeira vez, o Windows pergunta se deixa o TabVault aceder à rede: escolhe **Redes privadas** e **Permitir**. Sem isto, o telemóvel não consegue ligar-se.

**Se já usavas uma versão anterior (0.1 a 0.4):** na primeira vez, o TabVault procura a pasta antiga e **copia** as listas, tags, pastas virtuais, histórico e a pasta do arquivo. A pasta antiga fica igual. Podes apagá-la tu quando vires que está tudo. Se as tuas listas não aparecerem, usa **Definições → Os teus dados → Importar dados de uma versão anterior**.

O TabVault não tem janela própria: abre no browser. Para o fechar, **Definições → Fechar o TabVault**. Para voltar a abrir, o atalho TabVault.

## 2. Atualizar

Em **Definições → Atualizações**, o TabVault diz se há uma versão nova. Carrega em **Atualizar agora**: descarrega, instala e volta a abrir sozinho, em cerca de um minuto. Também aparece um aviso quando abres a app no PC.

Se o repositório do GitHub for privado, o GitHub só mostra as versões novas a quem tem uma chave. As Definições explicam como criar uma chave só de leitura (uma vez só) e onde a colar.

### Escolher o teu arquivo

No PC, abre **⚙︎ Definições**, escreve o caminho da pasta no disco externo (por exemplo `E:\Tablaturas`) e carrega em **Usar esta pasta**. A app indexa tudo. Com alguns milhares de ficheiros, isto pode demorar um ou dois minutos da primeira vez. Das vezes seguintes só lê o que mudou.

- **Se o disco estiver desligado**, a pesquisa continua a funcionar (o índice fica no PC). Só não abre os ficheiros.
- Quando juntares ficheiros novos ao arquivo, carrega em **⟳ Reindexar agora** (ou reinicia a app).

## 3. Usar no telemóvel Android

1. O telemóvel tem de estar na **mesma rede Wi-Fi** que o PC.
2. Abre no Chrome o endereço que aparece em ⚙︎ Definições, por exemplo `http://192.168.1.20:8765`.
3. No menu ⋮ do Chrome, escolhe **Adicionar ao ecrã principal** para ficar com um ícone.

> Dica: no router, reserva um IP fixo para o PC (chama-se “reserva DHCP”). Assim o endereço não muda.

### Modo offline no Android (usar as listas fora de casa)

O Chrome só deixa uma página guardar ficheiros para uso offline quando ela está em `https`. Em casa, a app usa `http`, por isso é preciso ativar uma opção do Chrome, só uma vez:

1. No Chrome do telemóvel, abre `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
2. Escreve o endereço da app (por exemplo `http://192.168.1.20:8765`), muda a opção para **Enabled** e carrega em **Relaunch**.
3. Abre a app, entra numa lista e carrega em **📱 Guardar no telemóvel**.

A partir daí, essa lista abre sem ligação ao PC: na rua, no ensaio ou em palco. Quando voltares a casa, abre **Listas → ⟳ Atualizar listas guardadas** e o telemóvel recebe as alterações. A sincronização vai **só num sentido (PC → telemóvel)**: o telemóvel nunca altera nada no PC.

Se preferires não mexer nos flags do Chrome, cada lista tem **⬇ Descarregar ZIP**, que copia os ficheiros para o telemóvel.

## 4. O que a app faz

| | |
|---|---|
| **Pesquisar** | Por música, artista, álbum, nome do ficheiro, pasta ou texto da letra (TXT, ChordPro, PDF). Não precisas de acentos: `joao` encontra “João”. Filtros por tipo. |
| **Explorar** | Árvore com vista por artista, género, álbum, A–Z ou pastas, e navegação no arquivo tal como está no disco. |
| **Ver** | TXT e ChordPro com acordes a cor, **transposição** (♭/♯), tamanho da letra e **rolagem automática**. Guitar Pro (.gp3/.gp4/.gp5/.gpx/.gp) e MusicXML desenhados no ecrã, com escolha de pista, tab ou pauta, e **reprodução de som**. Imagens. PDF (no Android abre no leitor de PDF do telemóvel). |
| **Listas** | Setlists ou listas de estudo. Muda a ordem, navega com anterior/seguinte, guarda no telemóvel e descarrega em ZIP. |
| **Editar cópia** | Num TXT ou ChordPro podes editar e guardar como **cópia nova**. O original fica intacto. Funciona também sem ligação: a cópia segue para o PC quando o telemóvel voltar a estar ligado. |
| **Enviar** | Envia ficheiros do telemóvel para o PC. |

## 5. Organizar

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
- Tudo fica em **Histórico**, com **↶ Desfazer**, e também no ficheiro `Documentos\TabVault\dados\historico.txt`. A exceção é «criar pasta»: desfazê-la seria apagar a pasta, por isso a app não o faz. Uma pasta vazia que não queiras podes apagá-la tu no Explorador.
- Listas, tags e pastas virtuais seguem os ficheiros quando eles mudam de sítio ou de nome. Isto também funciona quando moves ou mudas o nome de um ficheiro no Explorador do Windows: ao reindexar, a app reconhece-o pelo tamanho e pela data.
- Se quiseres a app outra vez só de leitura, põe `organizar_disco = nao` no `config.ini` (em `Documentos\TabVault`).

### Onde ficam as coisas que vêm do telemóvel

Tudo o que vem do telemóvel (envios e cópias editadas) fica em `Documentos\TabVault\dados\recebidos\<data>\`, **sempre como ficheiro novo**. Se o nome já existir, fica `nome (2)`. Estes ficheiros também aparecem na pesquisa e em **Explorar → Recebidos do telemóvel**. Se os quiseres no arquivo, copia-os tu mesmo no Explorador do Windows.

## 6. Como a app reconhece artista e música

Por esta ordem:

1. Etiquetas dentro do ficheiro: título e artista do Guitar Pro (.gp3/.gp4/.gp5/.gp), MusicXML e `{title:}`/`{artist:}` do ChordPro.
2. Nome do ficheiro no formato `Artista - Música.ext`.
3. Pasta: `Artista\Música.ext` ou `Artista\Álbum\Música.ext`.

Pastas genéricas como `Guitar Pro`, `PDF`, `Tabs`, letras soltas (`A`, `B`…) ou datas são ignoradas na procura do artista.

## 7. Segurança do arquivo (o que está garantido)

- A app nunca abre os ficheiros do arquivo para escrever: o conteúdo nunca é alterado.
- No arquivo, a app só faz o que pedires: criar pastas, mover e mudar nomes, sempre com `os.rename` (nunca copia e apaga). Recusa qualquer destino que já exista ou que fique fora do arquivo.
- Não existe nenhuma função para apagar ficheiros ou pastas.
- Os ficheiros vindos do telemóvel vão só para `dados\recebidos`, nunca por cima de outro.
- A app não arranca se a pasta `dados` estiver configurada dentro do arquivo.
- As atualizações só substituem o programa. Os dados em `Documentos\TabVault` e o arquivo nunca são tocados, nem ao desinstalar.
- Os testes automáticos (`testes\`) confirmam que, depois de indexar, pesquisar, receber envios, mover, mudar nomes e desfazer, o arquivo tem exatamente os mesmos ficheiros, com o mesmo conteúdo.
- Apagar uma lista ou uma pasta virtual apaga só isso na app, nunca os ficheiros.
- Artista, título, álbum e género editados na app ficam na base de dados da app e nunca são escritos nos ficheiros.

Para correr os testes: `py -3 -m unittest discover testes`

## 8. Limitações

- **Não tem palavra-passe.** Qualquer pessoa na tua rede Wi-Fi pode abrir a app e, desde a v0.2, mover ou mudar nomes no arquivo (nunca apagar). Numa rede de casa não há problema, mas não a uses em redes públicas.
- Mover e mudar nomes no disco só funciona com ligação ao PC. Sem ligação, o telemóvel mostra as listas guardadas, mas não as tags nem as pastas virtuais.
- Nos ficheiros `.gpx` (Guitar Pro 6), artista e título vêm do nome do ficheiro ou da pasta. O ficheiro em si abre normalmente no visualizador.
- PDFs digitalizados (só imagem) não têm texto pesquisável. A pesquisa usa o nome do ficheiro e a pasta.
- Fora de casa, a app só mostra as listas guardadas no telemóvel. Para chegar ao arquivo inteiro fora de casa, um próximo passo seria o Tailscale (VPN gratuita), que também dá `https` e dispensa o flag do Chrome.

## Para quem mexe no código

Cada versão está guardada no Git com uma etiqueta (`v0.1`, `v0.2`, …). Para publicar uma versão nova:

1. Muda `VERSION` em `app/server.py` e acrescenta o que mudou em `NOVIDADES.md`.
2. Envia para o ramo `main`. O GitHub Actions corre os testes no Windows, gera o `TabVault.exe` (PyInstaller) e o instalador (Inno Setup) e publica a Release `vX.Y.Z`. A app instalada encontra-a sozinha.

Correr a partir do código (precisa do Python 3.10+): duplo clique em `iniciar.bat`.

```
app\                     código (Python, sem dependências obrigatórias) e app web
app\local.py             onde ficam os dados (Documentos\TabVault) e cópia das versões antigas
app\atualizar.py         atualização automática a partir das Releases do GitHub
installer\               PyInstaller (tabvault.spec) e Inno Setup (tabvault.iss)
.github\workflows\       testes, instalador e publicação automáticos
exemplos\arquivo\        tablaturas de exemplo
testes\                  testes automáticos:  py -3 -m unittest discover testes
iniciar.bat              arranque a partir do código
```

Inclui o [alphaTab](https://alphatab.net) (MPL-2.0) para desenhar Guitar Pro e MusicXML, com a fonte Bravura (SIL OFL) e o soundfont Sonivox (Apache 2.0). As licenças estão em `app\static\vendor\alphatab\`. O instalador inclui o pypdf (BSD).
