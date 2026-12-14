# pytree

Visualizador hierárquico de arquivos e diretórios em Python, para Linux e ambientes HPC.

## Instalação

Requer Python 3.8 ou superior. O modo básico não precisa de dependências externas; `rich` habilita a apresentação colorida e `pathspec` é necessário para `--gitignore`.

```bash
git clone https://github.com/joaogerd/pytree.git
cd pytree
python3 -m pip install -r requirements.txt
mkdir -p ~/bin
install -m 755 tree ~/bin/tree
export PATH="$HOME/bin:$PATH"
hash -r
tree --help
```

Adicione `export PATH="$HOME/bin:$PATH"` ao `~/.bashrc` caso necessário. O interpretador é selecionado pelo ambiente Python ativo. O comando instalado pode preceder o `tree` do sistema no PATH.

## Uso (v0.3.0)

| Opção | Descrição |
| --- | --- |
| `-h`, `--help` | Ajuda e exemplos |
| `-v`, `--version` | Versão |
| `-d`, `--directories-only` | Somente diretórios e links para diretórios |
| `-L N`, `--depth N` | Profundidade máxima (raiz = 0) |
| `-a`, `--all` | Inclui ocultos |
| `-I`, `--ignore` | Exclui padrão glob (repetível) |
| `-P`, `--pattern` | Inclui padrão glob (repetível) |
| `-s`, `--size` | Tamanho em bytes |
| `-H`, `--human-readable` | Tamanho em unidades decimais, implica -s |
| `-D`, `--date` | Data de modificação |
| `-p`, `--permissions` | Permissões Unix |
| `-f`, `--full-path` | Caminhos absolutos |
| `--gitignore` | Aplica regras .gitignore |
| `--summary` | Estatísticas dos itens exibidos |
| `--no-icons` | Sem ícones |
| `--no-color` | Sem cores |
| `--json` | Saída JSON |
| `--markdown` | Saída Markdown |

```bash
tree -d -L 3
tree -P '*.nc*' -H --summary
tree -H -D -p
tree -a --gitignore -I '*.log'
tree --json -H --summary > /tmp/estrutura.json
tree --markdown --no-icons > /tmp/estrutura.md
```

Padrões repetidos são combinados por OU. Exclusões prevalecem sobre inclusões. Links simbólicos não são percorridos. Os tamanhos são aparentes, não espaço em disco, e o resumo considera apenas os itens apresentados (sem a raiz). O filtro `.gitignore` não consulta o índice Git ou exclusões globais. A estrutura selecionada é mantida em memória; use filtros e limite de profundidade em árvores HPC grandes. Códigos de saída: 0 sucesso, 1 erro parcial de leitura, 2 argumento inválido.

## Testes

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

A validação em JACI e EGEON ainda está pendente.
