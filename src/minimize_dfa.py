#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minimizador de DFA (Hopcroft) sem depender de argparse (compatível com ambientes bugados).
- Remove inacessíveis
- Completa com estado morto se faltar transição
- Minimiza via Hopcroft
- Renomeia estados A0, A1, ...
- Opção de exportar DOT

Uso:
  python -m src.minimize_dfa --in examples/dfa1.json --out minimized.json --dot minimized.dot
"""

import json
from collections import defaultdict, deque
import sys
from typing import Dict, Set, List

# ------------------------- Util: CLI simples (sem argparse) -------------------------
def _parse_cli(argv: list[str]) -> dict:
    """
    Parser simples para flags: --in, --out, --dot, -h/--help
    """
    args = {"inp": None, "out": None, "dot": None}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok in ("-h", "--help"):
            _print_help_and_exit()
        elif tok == "--in":
            i += 1
            if i >= len(argv):
                _die("--in requer um caminho de arquivo.")
            args["inp"] = argv[i]
        elif tok == "--out":
            i += 1
            if i >= len(argv):
                _die("--out requer um caminho de arquivo.")
            args["out"] = argv[i]
        elif tok == "--dot":
            i += 1
            if i >= len(argv):
                _die("--dot requer um caminho de arquivo.")
            args["dot"] = argv[i]
        else:
            _die(f"Flag desconhecida: {tok}")
        i += 1
    if not args["out"]:
        _die("Obrigatório informar --out <arquivo.json>")
    return args

def _print_help_and_exit():
    msg = (
        "Minimizador de DFA (Hopcroft)\n"
        "Uso:\n"
        "  python -m src.minimize_dfa --in <dfa.json> --out <minimized.json> [--dot <minimized.dot>]\n\n"
        "Observações:\n"
        "  - Se --in não for fornecido, lê o DFA de STDIN (JSON)\n"
        "  - Saída JSON sempre é gerada; DOT é opcional\n"
    )
    print(msg)
    sys.exit(0)

def _die(msg: str):
    print(f"Erro: {msg}", file=sys.stderr)
    print("Use -h ou --help para ajuda.", file=sys.stderr)
    sys.exit(2)

# ------------------------- Núcleo DFA -------------------------
def _ensure_complete_dfa(alphabet, states, start, finals, trans):
    """Garante que o DFA esteja completo; cria estado morto se faltar transição."""
    need_dead = False
    for s in states:
        for a in alphabet:
            if a not in trans[s]:
                need_dead = True
                break
        if need_dead:
            break

    all_states = set(states)
    if need_dead:
        dead = "__DEAD__"
        all_states.add(dead)
        for a in alphabet:
            trans[dead][a] = dead
        for s in list(all_states):
            for a in alphabet:
                if a not in trans[s]:
                    trans[s][a] = dead
    return tuple(sorted(all_states)), finals, trans

def _load_dfa(path: str | None):
    data = json.load(open(path, "r", encoding="utf-8")) if path else json.load(sys.stdin)

    try:
        alphabet = tuple(data["alphabet"])
        states = tuple(data["states"])
        start = data["start"]
        finals = set(data["finals"])
        transitions = data["transitions"]
    except KeyError as e:
        _die(f"Campo faltando no JSON: {e}")

    trans = defaultdict(dict)
    for s, a, t in transitions:
        trans[s][a] = t

    states, finals, trans = _ensure_complete_dfa(alphabet, states, start, finals, trans)

    return {
        "alphabet": alphabet,
        "states": states,
        "start": start,
        "finals": finals,
        "trans": trans
    }

def _reachable_only(dfa: Dict):
    """Mantém apenas estados alcançáveis a partir do estado inicial."""
    start = dfa["start"]
    trans = dfa["trans"]
    alphabet = dfa["alphabet"]

    seen: Set[str] = {start}
    q = deque([start])
    while q:
        s = q.popleft()
        for a in alphabet:
            t = trans[s][a]
            if t not in seen:
                seen.add(t)
                q.append(t)

    states = sorted(seen)
    finals = sorted(dfa["finals"].intersection(seen))
    trans2 = defaultdict(dict)
    for s in states:
        for a in alphabet:
            t = trans[s][a]
            if t in seen:
                trans2[s][a] = t

    return {
        "alphabet": dfa["alphabet"],
        "states": tuple(states),
        "start": dfa["start"],
        "finals": set(finals),
        "trans": trans2
    }

def _hopcroft(dfa: Dict):
    """Minimiza via algoritmo de Hopcroft; retorna dfa minimizado."""
    alphabet = dfa["alphabet"]
    states = set(dfa["states"])
    finals = set(dfa["finals"])
    trans = dfa["trans"]

    if not states:
        _die("DFA sem estados.")

    # partição inicial
    P: List[Set[str]] = []
    if finals:
        P = [finals, states - finals]
    else:
        P = [states]
    P = [b for b in P if b]

    # conjunto de blocos a refinar
    W: List[Set[str]] = [finals.copy()] if finals else [states.copy()]

    # predecessores por símbolo
    pred = {a: defaultdict(set) for a in alphabet}
    for s in states:
        for a in alphabet:
            t = trans[s][a]
            pred[a][t].add(s)

    while W:
        A = W.pop()
        for a in alphabet:
            X: Set[str] = set()
            for q in A:
                X |= pred[a].get(q, set())
            if not X:
                continue

            newP: List[Set[str]] = []
            for Y in P:
                inter = Y & X
                diff = Y - X
                if inter and diff:
                    newP.extend([inter, diff])
                    if Y in W:
                        W.remove(Y)
                        W.extend([inter, diff])
                    else:
                        W.append(inter if len(inter) <= len(diff) else diff)
                else:
                    newP.append(Y)
            P = newP

    # mapeia estado -> bloco
    blocks = [sorted(list(b)) for b in P]
    # ordenar para colocar o bloco do estado inicial primeiro
    blocks = sorted(blocks, key=lambda b: (0 if dfa["start"] in b else 1, len(b), b))

    name_of = {}
    for i, block in enumerate(blocks):
        rep = f"A{i}"
        for s in block:
            name_of[s] = rep

    states_min = sorted(set(name_of.values()))
    start_min = name_of[dfa["start"]]
    finals_min = sorted({name_of[s] for s in finals})

    trans_min = defaultdict(dict)
    for s in dfa["states"]:
        s2 = name_of[s]
        for a in alphabet:
            t2 = name_of[trans[s][a]]
            trans_min[s2][a] = t2

    # garante apenas alcançáveis após a renomeação
    dfa_min = {
        "alphabet": dfa["alphabet"],
        "states": tuple(states_min),
        "start": start_min,
        "finals": set(finals_min),
        "trans": trans_min
    }
    dfa_min = _reachable_only(dfa_min)
    return dfa_min

def _to_json_dict(dfa: Dict):
    transitions = []
    for s in dfa["states"]:
        for a in dfa["alphabet"]:
            transitions.append([s, a, dfa["trans"][s][a]])
    return {
        "alphabet": list(dfa["alphabet"]),
        "states": list(dfa["states"]),
        "start": dfa["start"],
        "finals": list(sorted(dfa["finals"])),
        "transitions": transitions
    }

def _to_dot(dfa: Dict, title="DFA Minimizado"):
    lines = []
    lines.append(f'digraph "{title}" {{')
    lines.append('  rankdir=LR;')
    lines.append('  node [shape=circle];')
    finals = set(dfa["finals"])
    for s in dfa["states"]:
        shape = "doublecircle" if s in finals else "circle"
        lines.append(f'  "{s}" [shape={shape}];')
    lines.append('  "__start__" [shape=point, label=""];')
    lines.append(f'  "__start__" -> "{dfa["start"]}";')

    grouped = defaultdict(list)
    for s in dfa["states"]:
        for a in dfa["alphabet"]:
            t = dfa["trans"][s][a]
            grouped[(s, t)].append(a)
    for (s, t), labels in grouped.items():
        lbl = ",".join(sorted(labels))
        lines.append(f'  "{s}" -> "{t}" [label="{lbl}"];')
    lines.append("}")
    return "\n".join(lines)

def minimize_pipeline(inp_path: str | None, out_json: str, out_dot: str | None):
    dfa = _load_dfa(inp_path)
    dfa = _reachable_only(dfa)
    dfa = _hopcroft(dfa)

    j = _to_json_dict(dfa)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=2)

    if out_dot:
        with open(out_dot, "w", encoding="utf-8") as f:
            f.write(_to_dot(dfa, title="DFA Minimizado"))

    return j

def main():
    # usa o parser simples no lugar de argparse
    args = _parse_cli(sys.argv[1:])
    result = minimize_pipeline(args["inp"], args["out"], args["dot"])
    print("Minimização concluída.")
    print(f"Estados: {len(result['states'])}")
    print(f"Finais : {len(result['finals'])}")
    print(f"Saída JSON: {args['out']}")
    if args["dot"]:
        print(f"Saída DOT : {args['dot']}")

if __name__ == "__main__":
    main()
