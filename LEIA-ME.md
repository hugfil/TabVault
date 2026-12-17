# Tablaturas — protótipo (v0.1)

Uma pequena app para organizar e pesquisar as tuas tablaturas. Corre no **PC Windows** (onde está ligado o disco externo com o arquivo) e usa-se no **browser do PC** ou no **Chrome do Android**, na rede Wi-Fi de casa.

**O arquivo nunca é alterado.** A app só **lê** a pasta do arquivo. O índice, as listas e tudo o que vem do telemóvel ficam na pasta `dados` da própria app, fora do arquivo.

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
| **Pastas** | Navegar no arquivo tal como está organizado no disco. |
| **Ver** | TXT e ChordPro com acordes a cor, **transposição** (♭/♯), tamanho da letra e **rolagem automática**. Guitar Pro (.gp3/.gp4/.gp5/.gpx/.gp) e MusicXML desenhados no ecrã, com escolha de pista, tab ou pauta, e **reprodução de som**. Imagens. PDF (no Android abre no leitor de PDF do telemóvel). |
| **Listas** | Setlists ou listas de estudo. Muda a ordem, navega com anterior/seguinte, guarda no telemóvel e descarrega em ZIP. |
| **Editar cópia** | Num TXT ou ChordPro podes editar e guardar como **cópia nova**. O original fica intacto. Funciona também sem ligação: a cópia segue para o PC quando o telemóvel voltar a estar ligado. |
| **Enviar** | Envia ficheiros do telemóvel para o PC. |

### Onde ficam as coisas que vêm do telemóvel

Tudo o que vem do telemóvel (envios e cópias editadas) fica em `dados\recebidos\<data>\`, **sempre como ficheiro novo**. Se o nome já existir, fica `nome (2)`. Estes ficheiros também aparecem na pesquisa e em **Pastas → Recebidos do telemóvel**. Se os quiseres no arquivo, copia-os tu mesmo no Explorador do Windows.

## 6. Como a app reconhece artista e música

Por esta ordem:

1. Etiquetas dentro do ficheiro: título e artista do Guitar Pro (.gp3/.gp4/.gp5/.gp), MusicXML e `{title:}`/`{artist:}` do ChordPro.
2. Nome do ficheiro no formato `Artista - Música.ext`.
3. Pasta: `Artista\Música.ext` ou `Artista\Álbum\Música.ext`.

Pastas genéricas como `Guitar Pro`, `PDF`, `Tabs`, letras soltas (`A`, `B`…) ou datas são ignoradas na procura do artista.

## 7. Segurança do arquivo (o que está garantido)

- A app só abre os ficheiros do arquivo em modo de leitura. Não tem nenhuma função para escrever, mover ou apagar no arquivo.
- A única função que grava ficheiros escreve só em `dados\recebidos`, nunca por cima de um ficheiro que já exista. Recusa-se a gravar se esse caminho estiver dentro do arquivo.
- A app não arranca se a pasta `dados` estiver configurada dentro do arquivo.
- Os testes automáticos (`testes\`) confirmam, com uma impressão digital de todos os ficheiros, que o arquivo fica exatamente igual depois de indexar, pesquisar, criar listas e receber envios.
- Apagar uma lista apaga só a lista, nunca os ficheiros.

Para correr os testes: `py -3 -m unittest discover testes`

## 8. Limitações deste protótipo

- **Não tem palavra-passe.** Qualquer pessoa na tua rede Wi-Fi pode abrir a app. Numa rede de casa não há problema, mas não a uses em redes públicas.
- Nos ficheiros `.gpx` (Guitar Pro 6), artista e título vêm do nome do ficheiro ou da pasta. O ficheiro em si abre normalmente no visualizador.
- PDFs digitalizados (só imagem) não têm texto pesquisável. A pesquisa usa o nome do ficheiro e a pasta.
- Fora de casa, a app só mostra as listas guardadas no telemóvel. Para chegar ao arquivo inteiro fora de casa, um próximo passo seria o Tailscale (VPN gratuita), que também dá `https` e dispensa o flag do Chrome.

## Ficheiros

```
iniciar.bat              arranque com um clique
iniciar-sem-janela.vbs   arranque sem janela (para pôr no Arranque do Windows)
config.ini               pasta do arquivo, pasta de dados e porta
app\                     código (Python, sem dependências obrigatórias) e app web
exemplos\arquivo\        tablaturas de exemplo
dados\                   criada ao arrancar: índice, listas e ficheiros recebidos
testes\                  testes automáticos
```

Inclui o [alphaTab](https://alphatab.net) (MPL-2.0) para desenhar Guitar Pro e MusicXML, com a fonte Bravura (SIL OFL) e o soundfont Sonivox (Apache 2.0). As licenças estão em `app\static\vendor\alphatab\`.
