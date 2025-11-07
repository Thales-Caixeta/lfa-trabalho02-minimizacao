# Trabalho 02 — Minimização de Autômatos (LFA)

Projeto em Python para **minimizar DFA** usando **Hopcroft**, com:
- remoção de estados inacessíveis
- completação automática com estado morto quando necessário
- renomeação de estados para `A0, A1, ...`
- exportação opcional para **DOT** (Graphviz)

## Requisitos
- Python 3.10+ (recomendado)
- Sem dependências extras (biblioteca padrão)
- Para visualizar o `.dot` como PNG, instale o Graphviz no sistema (app).

## Estrutura
```
Trabalho02-Minimizacao/
  src/
    __init__.py
    minimize_dfa.py
  examples/
    dfa1.json
  .venv/
  .gitignore
  requirements.txt
  README.md
```

## Formato de entrada (JSON)
```json
{
  "alphabet": ["0","1"],
  "states": ["q0","q1"],
  "start": "q0",
  "finals": ["q1"],
  "transitions": [
    ["q0","0","q0"],
    ["q0","1","q1"],
    ["q1","0","q0"],
    ["q1","1","q1"]
  ]
}
```

## Uso
Ative o ambiente e rode:
```powershell
.\.venv\Scripts\Activate.ps1
python -m src.minimize_dfa --in examples/dfa1.json --out minimized.json --dot minimized.dot
```

Saídas:
- `minimized.json` no mesmo formato do DFA, já minimizado.
- `minimized.dot` opcional para abrir no Graphviz.

Para renderizar o DOT em PNG via Graphviz:
```powershell
dot -Tpng minimized.dot -o minimized.png
```

## Observações
- O programa completa automaticamente transições faltantes com um estado morto.
- Depois remove estados inacessíveis e aplica Hopcroft.
- A renomeação prioriza o bloco que contém o estado inicial para virar `A0`.
